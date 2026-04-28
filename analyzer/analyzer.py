"""
analyzer/analyzer.py
--------------------
Compares scanned system data against the rules defined in
rules.json and classifies each dependency as:
  "ok"       – installed and meets minimum version requirement
  "outdated" – installed but below minimum required version
  "missing"  – not found on the system
"""

import json
import os
import sys
from typing import Any

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

_RULES_PATH = os.path.join(os.path.dirname(__file__), "rules.json")


# ---------------------------------------------------------------------------
# Version comparison helpers (no external dependencies needed)
# ---------------------------------------------------------------------------

def _to_tuple(version_str: str) -> tuple[int, ...]:
    """Convert '3.11.5' → (3, 11, 5).  Handles partial strings like '18'."""
    try:
        return tuple(int(x) for x in str(version_str).split("."))
    except ValueError:
        return (0,)


def _version_gte(current: str, minimum: str) -> bool:
    """Return True if current >= minimum."""
    cur = _to_tuple(current)
    req = _to_tuple(minimum)
    # Pad shorter tuple with zeros
    length = max(len(cur), len(req))
    cur = cur + (0,) * (length - len(cur))
    req = req + (0,) * (length - len(req))
    return cur >= req


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def load_rules() -> dict:
    with open(_RULES_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def analyze(scan_result: dict, custom_rules: dict | None = None) -> dict:
    """
    Compare *scan_result* against rules.json.

    Parameters
    ----------
    scan_result : dict
        Output of scanner.system_scan.run_scan().

    Returns
    -------
    dict mapping each tool name to a status dict, e.g.
    {
        "python": {
            "status": "ok",
            "current": "3.11.5",
            "min_required": "3.9.0",
            "recommended": "3.12.0",
            "required": true
        },
        "node": {
            "status": "outdated",
            "current": "16.3.0",
            "min_required": "18.0.0",
            "recommended": "20.0.0",
            "required": false
        },
        "git": {
            "status": "missing",
            "current": null,
            "min_required": "2.30.0",
            "recommended": "2.43.0",
            "required": true
        }
    }
    """
    rules = custom_rules if custom_rules is not None else load_rules()
    results: dict[str, Any] = {}

    for tool, rule in rules.items():
        current_version: str | None = scan_result.get(tool)
        min_ver: str = rule.get("min_version", "0.0.0")
        recommended: str = rule.get("recommended", min_ver)
        required: bool = rule.get("required", False)

        entry: dict[str, Any] = {
            "current": current_version,
            "min_required": min_ver,
            "recommended": recommended,
            "required": required,
        }

        if current_version is None:
            entry["status"] = "missing"
        elif _version_gte(current_version, min_ver):
            # Installed and meets minimum — check if also meets recommended
            entry["status"] = "ok"
            entry["needs_upgrade"] = not _version_gte(current_version, recommended)
        else:
            entry["status"] = "outdated"

        results[tool] = entry

    return results


if __name__ == "__main__":
    from scanner.system_scan import run_scan
    scan = run_scan()
    analysis = analyze(scan)
    print(json.dumps(analysis, indent=2))
