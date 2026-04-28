"""
scanner/check_node.py
---------------------
Detects the installed Node.js version.
Also checks for npm as a bonus signal.
"""

import re
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from utils.command_runner import run_command


_VERSION_RE = re.compile(r"v?(\d+\.\d+\.\d+)")


def _parse_version(output: str) -> str | None:
    match = _VERSION_RE.search(output)
    return match.group(1) if match else None


def check_node() -> dict:
    """
    Return a dict describing the detected Node.js installation.

    Returns
    -------
    {
        "node": "20.11.0",   # or None
        "npm":  "10.2.4"     # or None
    }
    """
    info: dict = {"node": None, "npm": None}

    node_res = run_command("node --version")
    if node_res["success"]:
        info["node"] = _parse_version(node_res["stdout"])

    npm_res = run_command("npm --version")
    if npm_res["success"]:
        info["npm"] = _parse_version(npm_res["stdout"])

    return info


if __name__ == "__main__":
    import json
    print(json.dumps(check_node(), indent=2))
