"""
ai_engine/recommender.py
------------------------
Generates actionable, platform-aware fix recommendations from
the analyzer output.  No external AI API required — pure logic.
"""

import platform
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# ---------------------------------------------------------------------------
# Platform-aware install commands
# ---------------------------------------------------------------------------

_OS = platform.system()  # "Windows" | "Linux" | "Darwin"

_FIX_COMMANDS: dict[str, dict[str, str]] = {
    "python": {
        "Windows": "winget install --id Python.Python.3.12 -e --source winget",
        "Linux":   "sudo apt update && sudo apt install -y python3.12",
        "Darwin":  "brew install python@3.12",
    },
    "node": {
        "Windows": "winget install --id OpenJS.NodeJS.LTS -e --source winget",
        "Linux":   "curl -fsSL https://deb.nodesource.com/setup_lts.x | sudo -E bash - && sudo apt install -y nodejs",
        "Darwin":  "brew install node@20",
    },
    "npm": {
        "Windows": "npm install -g npm@latest",
        "Linux":   "npm install -g npm@latest",
        "Darwin":  "npm install -g npm@latest",
    },
    "git": {
        "Windows": "winget install --id Git.Git -e --source winget",
        "Linux":   "sudo apt update && sudo apt install -y git",
        "Darwin":  "brew install git",
    },
}

_TOOL_LABELS = {
    "python": "Python",
    "node":   "Node.js",
    "npm":    "npm",
    "git":    "Git",
}


def _get_fix_command(tool: str) -> str:
    cmds = _FIX_COMMANDS.get(tool, {})
    return cmds.get(_OS, cmds.get("Linux", "See official documentation"))


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_recommendations(analysis: dict) -> list[dict]:
    """
    Convert analyzer output into a list of recommendation dicts.

    Each recommendation dict contains:
        tool        (str)  – tool name
        label       (str)  – human-readable tool label
        status      (str)  – "ok" | "outdated" | "missing"
        message     (str)  – human-readable description
        fix_command (str|None) – command to run, or None if no fix needed
        severity    (str)  – "info" | "warning" | "error"
        needs_upgrade (bool) – True if ok but below recommended
    """
    recommendations: list[dict] = []

    for tool, info in analysis.items():
        status = info["status"]
        current = info.get("current")
        min_req = info.get("min_required")
        recommended = info.get("recommended")
        needs_upgrade = info.get("needs_upgrade", False)
        label = _TOOL_LABELS.get(tool, tool.capitalize())
        fix_cmd = _get_fix_command(tool)

        if status == "missing":
            rec = {
                "tool": tool,
                "label": label,
                "status": "missing",
                "message": (
                    f"{label} is not installed. "
                    f"Minimum required: {min_req}. "
                    f"Recommended: {recommended}."
                ),
                "fix_command": fix_cmd,
                "severity": "error" if info.get("required") else "warning",
                "needs_upgrade": False,
            }

        elif status == "outdated":
            rec = {
                "tool": tool,
                "label": label,
                "status": "outdated",
                "message": (
                    f"{label} {current} is outdated. "
                    f"Minimum required: {min_req}. "
                    f"Recommended: {recommended}. "
                    f"Please update."
                ),
                "fix_command": fix_cmd,
                "severity": "error",
                "needs_upgrade": True,
            }

        else:  # ok
            if needs_upgrade:
                rec = {
                    "tool": tool,
                    "label": label,
                    "status": "ok",
                    "message": (
                        f"{label} {current} meets the minimum requirement ({min_req}), "
                        f"but upgrading to {recommended} is recommended."
                    ),
                    "fix_command": fix_cmd,
                    "severity": "warning",
                    "needs_upgrade": True,
                }
            else:
                rec = {
                    "tool": tool,
                    "label": label,
                    "status": "ok",
                    "message": (
                        f"{label} {current} is up to date. "
                        f"Meets minimum ({min_req}) and recommended ({recommended}) requirements."
                    ),
                    "fix_command": None,
                    "severity": "info",
                    "needs_upgrade": False,
                }

        recommendations.append(rec)

    return recommendations


def format_recommendations_cli(recommendations: list[dict]) -> str:
    """Return a pretty CLI string from recommendations list."""
    icons = {"info": "✅", "warning": "⚠️ ", "error": "❌"}
    lines = []
    for rec in recommendations:
        icon = icons.get(rec["severity"], "•")
        lines.append(f"  {icon}  {rec['message']}")
        if rec.get("fix_command"):
            lines.append(f"      → Fix: {rec['fix_command']}")
    return "\n".join(lines)


if __name__ == "__main__":
    import json
    from scanner.system_scan import run_scan
    from analyzer.analyzer import analyze

    recs = generate_recommendations(analyze(run_scan()))
    print(format_recommendations_cli(recs))
