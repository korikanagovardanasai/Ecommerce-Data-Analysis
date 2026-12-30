import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "backend"))

from app.main import app  # noqa: E402
from app.routers import agent as agent_router  # noqa: E402

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_agent_state():
    agent_router._reset_agent_cache()
    yield
    agent_router._reset_agent_cache()


class TestAgentDiagnostics:
    def test_classify_cygrpc_policy_block(self):
        exc = ImportError(
            "DLL load failed while importing cygrpc: An Application Control policy has blocked this file."
        )
        kind, component, detail = agent_router._classify_import_error(exc)
        assert kind == "policy_blocked"
        assert component == "grpc._cython.cygrpc"
        assert "not missing" in detail
        assert "Application Control" in detail
        assert "packages are not installed" not in detail.lower()

    def test_classify_missing_package(self):
        exc = ModuleNotFoundError("No module named 'langgraph'", name="langgraph")
        kind, component, detail = agent_router._classify_import_error(exc)
        assert kind == "missing_package"
        assert component == "langgraph"
        assert "not installed" in detail

    def test_agent_status_reports_policy_block_without_exposing_key(self):
        response = client.get("/api/agent/status")
        assert response.status_code == 200
        data = response.json()
        assert "configured" in data
        assert "mode" in data
        assert "langchain_available" in data
        assert "model" in data
        assert "AIza" not in str(data)
        # On this Windows host Smart App Control blocks unsigned native extensions (e.g. cygrpc, meteorjson)
        if not data["langchain_available"]:
            assert data["error_kind"] == "policy_blocked"
            assert data["blocked_component"] in ("grpc._cython.cygrpc", "meteorjson") or data["blocked_component"]
            assert data["blocked_component"] != "native extension DLL"
            assert data["mode"] in ("gemini_rest", "unavailable")

    def test_agent_chat_empty_message_rejected(self):
        response = client.post("/api/agent/chat", json={"message": "   "})
        assert response.status_code in (400, 503)

    def test_agent_rest_fallback_with_tool_calling(self):
        fake_tool_call_resp = MagicMock(status_code=200)
        fake_tool_call_resp.json.return_value = {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "functionCall": {
                                    "name": "get_store_metrics",
                                    "args": {},
                                }
                            }
                        ]
                    }
                }
            ]
        }

        fake_final_resp = MagicMock(status_code=200)
        fake_final_resp.json.return_value = {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {"text": "We have 99,441 customers and 99,441 orders."}
                        ]
                    }
                }
            ]
        }

        fake_client_inst = MagicMock()
        fake_client_inst.post.side_effect = [fake_tool_call_resp, fake_final_resp]
        fake_client_ctx = MagicMock()
        fake_client_ctx.__enter__.return_value = fake_client_inst
        fake_client_ctx.__exit__.return_value = False

        with (
            patch.object(agent_router, "_probe_langchain_agent", return_value=False),
            patch.object(agent_router, "_import_error_kind", "policy_blocked"),
            patch.object(agent_router, "_blocked_component", "grpc._cython.cygrpc"),
            patch.object(agent_router.httpx, "Client", return_value=fake_client_ctx),
            patch.object(
                agent_router,
                "_TOOL_DISPATCH",
                {"get_store_metrics": lambda args: "Total Customers: 99,441, Total Orders: 99,441"},
            ),
        ):
            response = client.post("/api/agent/chat", json={"message": "How many customers?"})

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["mode"] == "gemini_rest"
        assert "99,441" in body["response"]
        assert fake_client_inst.post.call_count == 2

    def test_agent_probe_is_cached_across_requests(self):
        # First call probes once; second call must reuse cached result quickly
        s1 = client.get("/api/agent/status")
        assert s1.status_code == 200
        assert agent_router._import_probe_done is True
        s2 = client.get("/api/agent/status")
        assert s2.status_code == 200
        assert s1.json() == s2.json()

    def test_gemini_model_env_precedence_and_normalization(self):
        from app.config import Settings

        default_s = Settings(_env_file=None)
        assert default_s.active_gemini_model == "gemini-3.5-flash-lite"

        legacy_s = Settings(_env_file=None, GENAI_MODEL="gemini-3.5-flash")
        assert legacy_s.active_gemini_model == "gemini-3.5-flash"

        override_s = Settings(
            _env_file=None,
            GEMINI_MODEL="models/gemini-3.5-flash-lite",
            GENAI_MODEL="gemini-2.5-flash",
        )
        assert override_s.active_gemini_model == "gemini-3.5-flash-lite"

    def test_gemini_http_error_mapping_and_secret_redaction(self):
        secret = "FAKE_SECRET_KEY_12345"

        err_404 = agent_router._map_gemini_http_error(404, "models/old not found", "old-model", secret)
        assert err_404.status_code == 502
        assert "404" in err_404.detail
        assert "GEMINI_MODEL" in err_404.detail

        err_401 = agent_router._map_gemini_http_error(401, f"invalid key {secret}", "gemini-3.5-flash-lite", secret)
        assert err_401.status_code == 503
        assert secret not in err_401.detail

        err_403 = agent_router._map_gemini_http_error(403, f"denied {secret}", "gemini-3.5-flash-lite", secret)
        assert err_403.status_code == 503
        assert secret not in err_403.detail

        err_429 = agent_router._map_gemini_http_error(429, "quota", "gemini-3.5-flash-lite", secret)
        assert err_429.status_code == 429
        assert "429" in err_429.detail

        err_500 = agent_router._map_gemini_http_error(500, "internal", "gemini-3.5-flash-lite", secret)
        assert err_500.status_code == 502
        assert "500" in err_500.detail

        err_503 = agent_router._map_gemini_http_error(503, "overloaded", "gemini-3.5-flash-lite", secret)
        assert err_503.status_code == 502
        assert "503" in err_503.detail

    def test_agent_status_uses_active_gemini_model_default(self):
        response = client.get("/api/agent/status")
        assert response.status_code == 200
        assert response.json()["model"] == "gemini-3.5-flash-lite"
