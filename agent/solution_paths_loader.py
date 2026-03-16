"""Load solution paths (where to go and what to do) per category for new billing ops."""
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from agent.config import DATA_DIR

SOLUTION_PATHS_PATH = DATA_DIR / "solution_paths.json"


def load_solution_paths() -> List[Dict[str, Any]]:
    """Load paths from data/solution_paths.json."""
    if not SOLUTION_PATHS_PATH.exists():
        return []
    try:
        data = json.loads(SOLUTION_PATHS_PATH.read_text(encoding="utf-8"))
        return data.get("paths") or []
    except Exception:
        return []


def get_solution_path(bucket: str, sub_type: str) -> Optional[Dict[str, Any]]:
    """
    Return solution path for this category: { "label": "...", "steps": [ {"tool": "...", "action": "..."}, ... ] }.
    Matches exact (bucket + sub_type) first, then bucket-only fallback.
    """
    paths = load_solution_paths()
    # Exact match
    for p in paths:
        if (p.get("bucket") == bucket and (p.get("sub_type") or "").strip() == (sub_type or "").strip()):
            return {"label": p.get("label", ""), "steps": p.get("steps") or []}
    # Bucket-only fallback (first matching bucket)
    for p in paths:
        if p.get("bucket") == bucket:
            return {"label": p.get("label", ""), "steps": p.get("steps") or []}
    return None
