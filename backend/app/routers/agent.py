import logging
import re
from threading import Lock
from typing import Any, Dict, List, Optional

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.config import get_settings
from app.services.ai_tools import (
    _get_order_status,
    _get_popular_products,
    _get_store_metrics,
    _search_categories,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/agent", tags=["AI Agent"])

SYSTEM_MESSAGE = """You are an intelligent AI assistant for an E-Commerce platform.
Your goal is to answer the user's queries accurately by using the provided tools.
- Do NOT invent product information.
- Always use the tools to retrieve product and store information.
- Give concise but useful answers.
- If a user asks for order status, use the get_order_status tool.
- Be helpful and friendly!
"""

MAX_HISTORY_MESSAGES = 20
AGENT_TIMEOUT_SECONDS = 30.0
MAX_TOOL_ITERATIONS = 5

GEMINI_REST_TOOLS = [
    {
        "functionDeclarations": [
            {
                "name": "get_store_metrics",
                "description": "Returns general metrics about the store like total customers, total orders, and total revenue.",
                "parameters": {"type": "OBJECT", "properties": {}},
            },
            {
                "name": "search_categories",
                "description": "Returns a list of all product categories available in the store.",
                "parameters": {"type": "OBJECT", "properties": {}},
            },
            {
                "name": "get_popular_products",
                "description": "Returns the most popular products, optionally filtered by a specific category.",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {
                        "category": {
                            "type": "STRING",
                            "description": "Optional product category filter.",
                        },
                        "limit": {
                            "type": "INTEGER",
                            "description": "Maximum number of products to return (default 5).",
                        },
                    },
                },
            },
            {
                "name": "get_order_status",
                "description": "Returns the status of a specific order by order_id. Use this when a user asks for information about a specific order.",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {
                        "order_id": {
                            "type": "STRING",
                            "description": "The exact order ID to look up.",
                        },
                    },
                    "required": ["order_id"],
                },
            },
        ]
    }
]

_TOOL_DISPATCH = {
    "get_store_metrics": lambda args: _get_store_metrics(),
    "search_categories": lambda args: _search_categories(),
    "get_popular_products": lambda args: _get_popular_products(
        category=args.get("category"),
        limit=int(args.get("limit", 5)),
    ),
    "get_order_status": lambda args: _get_order_status(str(args.get("order_id", ""))),
}


class ChatRequest(BaseModel):
    message: str
    history: Optional[List[Dict[str, Any]]] = None


_agent_lock = Lock()
_cached_agent: Any = None
_cached_agent_config: Optional[tuple[str, str]] = None
_import_probe_done = False
_langchain_available = False
_import_error_kind: Optional[str] = None  # None | "policy_blocked" | "missing_package" | "other"
_import_error_detail: Optional[str] = None
_blocked_component: Optional[str] = None


def _classify_import_error(exc: BaseException) -> tuple[str, Optional[str], str]:
    """Classify an AI dependency import failure without misreporting policy blocks as missing packages."""
    msg = str(exc)
    lower = msg.lower()
    is_policy_block = any(
        token in lower
        for token in (
            "application control",
            "dll load failed",
            "policy has blocked",
            "cygrpc",
            "smart app control",
            "device guard",
        )
    )
    if is_policy_block:
        match = re.search(r"importing\s+([A-Za-z0-9_.-]+)", msg)
        if "cygrpc" in lower:
            component = "grpc._cython.cygrpc"
        elif match:
            component = match.group(1)
        else:
            component = "native extension DLL"
        return (
            "policy_blocked",
            component,
            (
                f"Windows Application Control policy blocked the native extension '{component}' "
                f"required by the AI package stack ({msg}). "
                "The Python packages are installed, not missing. "
                "To restore the native LangChain gRPC path safely, use an administrator-approved option: "
                "upgrade to a REST-only Google GenAI integration (langchain-google-genai>=4.0.0 with google-genai), "
                "run the backend in WSL2/Docker/Linux, or ask your Windows administrator to approve the signed binary."
            ),
        )

    if isinstance(exc, ModuleNotFoundError):
        missing = getattr(exc, "name", None) or msg
        return (
            "missing_package",
            missing,
            f"Required AI package '{missing}' is not installed ({msg}). Install dependencies from backend/requirements.txt.",
        )

    return ("other", None, f"Failed to load AI agent dependencies ({msg}).")


def _probe_langchain_agent() -> bool:
    """Probe LangChain + LangGraph imports once and cache the result so requests stay fast."""
    global _import_probe_done, _langchain_available, _import_error_kind, _import_error_detail, _blocked_component
    if _import_probe_done:
        return _langchain_available

    with _agent_lock:
        if _import_probe_done:
            return _langchain_available
        try:
            import langchain_core.messages  # noqa: F401
            from langchain_google_genai import ChatGoogleGenerativeAI  # noqa: F401
            from langgraph.prebuilt import create_react_agent  # noqa: F401
            from app.services.ai_tools import build_agent_tools  # noqa: F401

            _langchain_available = True
            _import_error_kind = None
            _import_error_detail = None
            _blocked_component = None
        except (ImportError, OSError) as exc:
            _langchain_available = False
            _import_error_kind, _blocked_component, _import_error_detail = _classify_import_error(exc)
            logger.warning("LangChain Gemini agent unavailable (%s): %s", _import_error_kind, _import_error_detail)
        finally:
            _import_probe_done = True

    return _langchain_available


def _reset_agent_cache() -> None:
    """Reset cached agent and import probe state (used in tests)."""
    global _cached_agent, _cached_agent_config, _import_probe_done
    global _langchain_available, _import_error_kind, _import_error_detail, _blocked_component
    with _agent_lock:
        _cached_agent = None
        _cached_agent_config = None
        _import_probe_done = False
        _langchain_available = False
        _import_error_kind = None
        _import_error_detail = None
        _blocked_component = None


def get_ai_agent():
    """Return a cached LangChain/LangGraph ReAct agent instance."""
    global _cached_agent, _cached_agent_config
    settings = get_settings()
    api_key = settings.GENAI_API_KEY
    if not api_key:
        raise HTTPException(status_code=503, detail="GENAI_API_KEY is not configured in backend/.env")

    if not _probe_langchain_agent():
        raise HTTPException(
            status_code=503,
            detail=_import_error_detail or "AI agent dependencies could not be loaded.",
        )

    config_key = (api_key, settings.GENAI_MODEL)
    with _agent_lock:
        if _cached_agent is not None and _cached_agent_config == config_key:
            return _cached_agent

        from langchain_google_genai import ChatGoogleGenerativeAI
        from langgraph.prebuilt import create_react_agent
        from app.services.ai_tools import build_agent_tools

        llm = ChatGoogleGenerativeAI(
            model=settings.GENAI_MODEL,
            google_api_key=api_key,
            temperature=0,
            timeout=AGENT_TIMEOUT_SECONDS,
        )
        _cached_agent = create_react_agent(llm, tools=build_agent_tools(), prompt=SYSTEM_MESSAGE)
        _cached_agent_config = config_key
        return _cached_agent


def _invoke_gemini_rest(message: str, history: Optional[List[Dict[str, Any]]], api_key: str, model: str) -> str:
    """Call the official Google Gemini HTTPS REST API with tool calling via httpx (no gRPC/cygrpc DLL needed)."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }

    contents: List[Dict[str, Any]] = []
    if history:
        for msg in history[-MAX_HISTORY_MESSAGES:]:
            if msg.get("isError") or msg.get("role") == "system":
                continue
            role = "user" if msg.get("role") == "user" else "model"
            text = str(msg.get("content", "")).strip()
            if text:
                contents.append({"role": role, "parts": [{"text": text}]})

    contents.append({"role": "user", "parts": [{"text": message}]})

    with httpx.Client(timeout=AGENT_TIMEOUT_SECONDS) as client:
        for _ in range(MAX_TOOL_ITERATIONS):
            payload = {
                "systemInstruction": {"parts": [{"text": SYSTEM_MESSAGE}]},
                "contents": contents,
                "tools": GEMINI_REST_TOOLS,
                "generationConfig": {"temperature": 0},
            }
            resp = client.post(url, headers=headers, json=payload)

            if resp.status_code == 429:
                raise HTTPException(status_code=429, detail="Gemini API quota exceeded. Please try again later.")
            if resp.status_code in (401, 403):
                raise HTTPException(status_code=503, detail="Gemini API key is invalid or unauthorized.")
            if resp.status_code >= 400:
                detail = resp.text[:300]
                try:
                    err_json = resp.json()
                    detail = err_json.get("error", {}).get("message", detail)
                except ValueError:
                    pass
                raise HTTPException(status_code=502, detail=f"Gemini API error ({resp.status_code}): {detail}")

            data = resp.json()
            candidates = data.get("candidates") or []
            if not candidates:
                return "I could not generate a response for that query."

            model_content = candidates[0].get("content") or {}
            parts = model_content.get("parts") or []
            function_calls = [p["functionCall"] for p in parts if "functionCall" in p]

            if not function_calls:
                text_parts = [p["text"] for p in parts if "text" in p]
                return "".join(text_parts).strip() or "I could not find an answer."

            # Append model turn and execute requested read-only store tools
            contents.append({"role": "model", "parts": parts})
            response_parts = []
            for fc in function_calls:
                fn_name = fc.get("name", "")
                fn_args = fc.get("args") or {}
                handler = _TOOL_DISPATCH.get(fn_name)
                if handler is None:
                    tool_output = f"Unknown tool: {fn_name}"
                else:
                    try:
                        tool_output = handler(fn_args)
                    except Exception as tool_exc:
                        logger.exception("AI tool '%s' failed", fn_name)
                        tool_output = f"Error running tool {fn_name}: {tool_exc}"
                response_parts.append(
                    {
                        "functionResponse": {
                            "name": fn_name,
                            "response": {"result": tool_output},
                        }
                    }
                )
            contents.append({"role": "user", "parts": response_parts})

    return "I ran out of steps while querying the store data. Please try a simpler question."


@router.get("/status")
def agent_status():
    """Report AI agent readiness and exact failure reason without exposing secrets."""
    settings = get_settings()
    configured = bool(settings.GENAI_API_KEY)
    langchain_ok = _probe_langchain_agent()

    if not configured:
        mode = "unavailable"
        reason = "GENAI_API_KEY is not configured in backend/.env."
    elif langchain_ok:
        mode = "langchain"
        reason = None
    elif _import_error_kind == "policy_blocked":
        mode = "gemini_rest"
        reason = _import_error_detail
    else:
        mode = "unavailable"
        reason = _import_error_detail

    return {
        "configured": configured,
        "available": mode != "unavailable",
        "mode": mode,
        "langchain_available": langchain_ok,
        "error_kind": _import_error_kind,
        "blocked_component": _blocked_component,
        "reason": reason,
        "model": settings.GENAI_MODEL,
    }


@router.post("/chat")
def chat_with_agent(request: ChatRequest):
    settings = get_settings()
    api_key = settings.GENAI_API_KEY
    if not api_key:
        raise HTTPException(status_code=503, detail="GENAI_API_KEY is not configured in backend/.env")

    clean_message = request.message.strip()
    if not clean_message:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    langchain_ok = _probe_langchain_agent()

    # Primary path: LangChain + LangGraph ReAct agent
    if langchain_ok:
        try:
            from langchain_core.messages import AIMessage, HumanMessage

            agent = get_ai_agent()
            messages = []
            if request.history:
                for msg in request.history[-MAX_HISTORY_MESSAGES:]:
                    if msg.get("isError") or msg.get("role") == "system":
                        continue
                    if msg.get("role") == "user":
                        messages.append(HumanMessage(content=str(msg.get("content", ""))))
                    elif msg.get("role") == "assistant":
                        messages.append(AIMessage(content=str(msg.get("content", ""))))

            messages.append(HumanMessage(content=clean_message))
            response = agent.invoke({"messages": messages})

            output = "I could not find an answer."
            if "messages" in response and len(response["messages"]) > 0:
                content = response["messages"][-1].content
                if isinstance(content, list):
                    text_parts = []
                    for part in content:
                        if isinstance(part, dict) and "text" in part:
                            text_parts.append(part["text"])
                        elif isinstance(part, str):
                            text_parts.append(part)
                    output = "".join(text_parts)
                else:
                    output = str(content)

            return {"response": output, "success": True, "mode": "langchain"}
        except HTTPException:
            raise
        except Exception as e:
            logger.exception("AI agent error")
            error_msg = str(e)
            if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg:
                raise HTTPException(status_code=429, detail="API Quota Exceeded")
            if "timeout" in error_msg.lower() or "deadline" in error_msg.lower():
                raise HTTPException(status_code=504, detail="AI agent request timed out.")
            raise HTTPException(status_code=500, detail=error_msg)

    # Fallback path: when Windows Application Control blocks grpcio/cygrpc,
    # use the official Gemini HTTPS REST API via httpx with the same read-only tools.
    if _import_error_kind == "policy_blocked":
        try:
            output = _invoke_gemini_rest(clean_message, request.history, api_key, settings.GENAI_MODEL)
            return {
                "response": output,
                "success": True,
                "mode": "gemini_rest",
                "warning": _blocked_component
                and f"Using Gemini HTTPS REST API because Windows Application Control blocked '{_blocked_component}'.",
            }
        except HTTPException:
            raise
        except httpx.TimeoutException:
            raise HTTPException(status_code=504, detail="AI agent request timed out.")
        except httpx.RequestError as exc:
            logger.warning("Gemini REST fallback unreachable: %s", exc)
            raise HTTPException(
                status_code=503,
                detail=(
                    f"{_import_error_detail} "
                    f"HTTPS REST fallback could not reach the Gemini API ({type(exc).__name__})."
                ),
            )
        except Exception as exc:
            logger.exception("Gemini REST fallback error")
            raise HTTPException(status_code=500, detail=f"AI agent error: {exc}")

    raise HTTPException(
        status_code=503,
        detail=_import_error_detail or "AI agent dependencies are unavailable.",
    )
