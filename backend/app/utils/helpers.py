import math
from datetime import datetime
from typing import Any, Dict, List

def paginate(query: Any, page: int, page_size: int) -> Dict[str, Any]:
    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    total_pages = math.ceil(total / page_size) if page_size else 0
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages
    }

def safe_divide(a: float, b: float, default: float = 0) -> float:
    try:
        return a / b if b != 0 else default
    except Exception:
        return default

def format_currency(value: float) -> str:
    return f"{value:.2f}"

def parse_date(date_str: str) -> datetime | None:
    formats = [
        "%Y-%m-%d",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%d/%m/%Y"
    ]
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    return None
