"""
scanner/check_git.py
--------------------
Detects whether Git is installed and which version is present.
"""

import re
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from utils.command_runner import run_command


_VERSION_RE = re.compile(r"git version\s+(\d+\.\d+\.\d+)", re.IGNORECASE)


def _parse_version(output: str) -> str | None:
    match = _VERSION_RE.search(output)
    return match.group(1) if match else None


def check_git() -> dict:
    """
    Return a dict describing the detected Git installation.

    Returns
    -------
    {
        "git": "2.43.0"   # version string, or None if missing
    }
    """
    result = run_command("git --version")
    if result["success"]:
        version = _parse_version(result["stdout"])
        return {"git": version or "installed"}

    return {"git": None}


if __name__ == "__main__":
    import json
    print(json.dumps(check_git(), indent=2))
