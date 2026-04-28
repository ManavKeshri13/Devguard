"""
scanner/check_python.py
-----------------------
Detects the installed Python version.
Tries 'python', then 'python3' as a fallback so it works on
both Windows and Unix-like systems.
"""

import re
import sys
import os

# Allow running as a standalone script
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from utils.command_runner import run_command


_VERSION_RE = re.compile(r"Python\s+(\d+\.\d+\.\d+)", re.IGNORECASE)


def _parse_version(output: str) -> str | None:
    """Extract 'X.Y.Z' from a 'Python X.Y.Z' string."""
    match = _VERSION_RE.search(output)
    return match.group(1) if match else None


def check_python() -> dict:
    """
    Return a dict describing the detected Python installation.

    Returns
    -------
    {
        "python": "3.11.5"   # version string, or None if not found
    }
    """
    for cmd in ("python --version", "python3 --version"):
        result = run_command(cmd)
        # Python <=3.3 wrote version to stderr; >=3.4 writes to stdout
        raw = result["stdout"] or result["stderr"]
        version = _parse_version(raw)
        if version:
            return {"python": version}

    return {"python": None}


if __name__ == "__main__":
    import json
    print(json.dumps(check_python(), indent=2))
