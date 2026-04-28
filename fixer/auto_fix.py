"""
fixer/auto_fix.py
-----------------
Executes fix commands suggested by the recommender.

SAFETY: Every command is shown to the user BEFORE execution.
        A [y/N] confirmation prompt is required per command.
        Nothing runs without explicit approval.
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from utils.command_runner import run_command

# ANSI colours (degrade gracefully on Windows without ANSI support)
_RED    = "\033[91m"
_GREEN  = "\033[92m"
_YELLOW = "\033[93m"
_CYAN   = "\033[96m"
_BOLD   = "\033[1m"
_RESET  = "\033[0m"


def _print_banner(text: str, colour: str = _CYAN) -> None:
    width = 60
    print(f"\n{colour}{_BOLD}{'─' * width}")
    print(f"  {text}")
    print(f"{'─' * width}{_RESET}\n")


def _confirm(prompt: str) -> bool:
    """Prompt the user for y/n confirmation.  Default is NO (safe)."""
    try:
        answer = input(f"{_YELLOW}{prompt} [y/N]: {_RESET}").strip().lower()
        return answer in ("y", "yes")
    except (KeyboardInterrupt, EOFError):
        print("\nAborted.")
        return False


def run_fixes(recommendations: list[dict], auto_approve: bool = False) -> list[dict]:
    """
    Iterate over recommendations that have a fix_command and
    offer to execute each one after explicit user confirmation.

    Parameters
    ----------
    recommendations : list[dict]
        Output from ai_engine.recommender.generate_recommendations().
    auto_approve : bool
        If True, skip confirmation prompts (for API/non-interactive use).
        ONLY set to True when the caller has already obtained consent.

    Returns
    -------
    List of result dicts:
        {
            "tool": str,
            "command": str,
            "approved": bool,
            "success": bool | None,   # None if not approved
            "output": str,
            "error": str | None
        }
    """
    fixable = [r for r in recommendations if r.get("fix_command") and r["status"] != "ok"]
    upgrade_ok = [r for r in recommendations
                  if r.get("fix_command") and r["status"] == "ok" and r.get("needs_upgrade")]

    all_actionable = fixable + upgrade_ok

    if not all_actionable:
        print(f"{_GREEN}✅  Nothing to fix — your environment looks great!{_RESET}")
        return []

    _print_banner("DevGuard Auto-Fix Engine", _CYAN)
    print(f"  Found {len(fixable)} issue(s) and {len(upgrade_ok)} upgrade suggestion(s).\n")

    results: list[dict] = []

    for rec in all_actionable:
        tool    = rec["tool"]
        label   = rec["label"]
        cmd     = rec["fix_command"]
        status  = rec["status"]
        severity_colour = _RED if rec["severity"] == "error" else _YELLOW

        print(f"{severity_colour}{_BOLD}[{label}]{_RESET}  {rec['message']}")
        print(f"  {_CYAN}Command:{_RESET} {cmd}\n")

        approved = auto_approve or _confirm(f"  Execute fix for {label}?")

        result_entry: dict = {
            "tool":     tool,
            "command":  cmd,
            "approved": approved,
            "success":  None,
            "output":   "",
            "error":    None,
        }

        if not approved:
            print(f"  {_YELLOW}Skipped.{_RESET}\n")
            results.append(result_entry)
            continue

        print(f"  {_CYAN}Running…{_RESET}")
        run_result = run_command(cmd, timeout=300)

        result_entry["success"] = run_result["success"]
        result_entry["output"]  = run_result["stdout"] or run_result["stderr"]
        result_entry["error"]   = run_result.get("error")

        if run_result["success"]:
            print(f"  {_GREEN}✅  {label} fixed successfully!{_RESET}")
        else:
            err = run_result.get("error") or run_result["stderr"] or "Unknown error"
            print(f"  {_RED}❌  Fix failed: {err}{_RESET}")

        print()
        results.append(result_entry)

    return results


if __name__ == "__main__":
    from scanner.system_scan import run_scan
    from analyzer.analyzer import analyze
    from ai_engine.recommender import generate_recommendations

    recs = generate_recommendations(analyze(run_scan()))
    run_fixes(recs)
