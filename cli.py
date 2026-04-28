"""
cli.py
------
DevGuard command-line interface.

Usage:
    python cli.py scan        - Print raw system scan as JSON
    python cli.py analyze     - Scan -> analyze, show statuses
    python cli.py recommend   - Scan -> analyze -> recommendations
    python cli.py fix         - Full pipeline with auto-fix (y/n prompts)
    python cli.py report      - Pretty full report
    python cli.py serve       - Start the Flask API server
    python cli.py projects    - List registered projects
    python cli.py add-project <path>   - Register a project
    python cli.py init        - Create a starter devguard.json in a folder

All pipeline commands accept --project <path> to run against a specific
project's devguard.json instead of the global rules.
"""

import argparse
import json
import sys
import os

# Force UTF-8 output on Windows to avoid cp1252 encoding errors
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    os.system("")  # Enable ANSI escape codes in Windows console

# Make sure imports work regardless of CWD
sys.path.insert(0, os.path.dirname(__file__))

from scanner.system_scan import run_scan
from analyzer.analyzer import analyze
from ai_engine.recommender import generate_recommendations, format_recommendations_cli
from fixer.auto_fix import run_fixes
from projects.project_manager import (
    list_projects, add_project, remove_project,
    get_project_rules, init_project_config, export_snapshot,
)

# ANSI colours
_BOLD   = "\033[1m"
_CYAN   = "\033[96m"
_GREEN  = "\033[92m"
_YELLOW = "\033[93m"
_RED    = "\033[91m"
_DIM    = "\033[2m"
_RESET  = "\033[0m"

DEVGUARD_BANNER = f"""
{_CYAN}{_BOLD}
  +--------------------------------------------------+
  |   DevGuard  -  Environment Scanner & Fixer       |
  |   Automated  |  Safe  |  Cross-Platform          |
  +--------------------------------------------------+
{_RESET}{_DIM}  Automated developer environment scanner & fixer{_RESET}
"""

STATUS_ICONS = {
    "ok":       f"{_GREEN}[OK]{_RESET}",
    "outdated": f"{_YELLOW}[OUTDATED]{_RESET}",
    "missing":  f"{_RED}[MISSING]{_RESET}",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_rules_for_args(args) -> dict | None:
    """Return custom rules dict if --project was given, else None (use defaults)."""
    project_path = getattr(args, "project", None)
    if not project_path:
        return None
    # Try loading directly from path (no need to be registered)
    from projects.project_manager import _read_project_config, project_config_to_rules
    try:
        config = _read_project_config(project_path)
        return project_config_to_rules(config)
    except (FileNotFoundError, ValueError) as exc:
        print(f"{_RED}Error: {exc}{_RESET}")
        sys.exit(1)


def _print_project_banner(args) -> None:
    project_path = getattr(args, "project", None)
    if project_path:
        from projects.project_manager import _read_project_config
        try:
            cfg = _read_project_config(project_path)
            name = cfg.get("name", os.path.basename(project_path))
            desc = cfg.get("description", "")
            print(f"\n{_CYAN}{_BOLD}Project: {name}{_RESET}")
            if desc:
                print(f"{_DIM}  {desc}{_RESET}")
            print(f"{_DIM}  Path: {project_path}{_RESET}\n")
        except Exception:
            print(f"\n{_CYAN}Project: {project_path}{_RESET}\n")


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def cmd_scan(args):
    print(f"\n{_CYAN}{_BOLD}Scanning system...{_RESET}\n")
    result = run_scan()
    print(json.dumps(result, indent=2))


def cmd_analyze(args):
    _print_project_banner(args)
    print(f"\n{_CYAN}{_BOLD}Running analysis...{_RESET}\n")
    rules = _get_rules_for_args(args)
    scan = run_scan()
    analysis = analyze(scan, custom_rules=rules)
    width = 10
    header = f"  {'Tool':<{width}}  {'Status':<20}  {'Current':<12}  {'Min Required'}"
    print(f"{_BOLD}{header}{_RESET}")
    print("  " + "-" * 60)
    for tool, info in analysis.items():
        status_str = STATUS_ICONS.get(info["status"], info["status"])
        current = info.get("current") or "-"
        min_req = info.get("min_required", "-")
        print(f"  {tool:<{width}}  {status_str:<30}  {current:<12}  {min_req}")
    print()


def cmd_recommend(args):
    _print_project_banner(args)
    print(f"\n{_CYAN}{_BOLD}Generating recommendations...{_RESET}\n")
    rules = _get_rules_for_args(args)
    recs = generate_recommendations(analyze(run_scan(), custom_rules=rules))
    print(format_recommendations_cli(recs))
    print()


def cmd_fix(args):
    _print_project_banner(args)
    print(f"\n{_CYAN}{_BOLD}Running full pipeline...{_RESET}\n")
    rules = _get_rules_for_args(args)
    recs = generate_recommendations(analyze(run_scan(), custom_rules=rules))
    print(format_recommendations_cli(recs))
    run_fixes(recs)


def cmd_report(args):
    print(DEVGUARD_BANNER)
    _print_project_banner(args)
    rules = _get_rules_for_args(args)

    print(f"{_BOLD}{'-' * 64}{_RESET}")
    print(f"{_BOLD}  SYSTEM SCAN{_RESET}")
    print(f"{_BOLD}{'-' * 64}{_RESET}")
    scan = run_scan()
    for k, v in scan.items():
        print(f"  {k:<14} {v}")

    print(f"\n{_BOLD}{'-' * 64}{_RESET}")
    print(f"{_BOLD}  ANALYSIS{_RESET}")
    if rules:
        print(f"{_DIM}  (compared against project requirements){_RESET}")
    print(f"{_BOLD}{'-' * 64}{_RESET}")
    analysis = analyze(scan, custom_rules=rules)
    for tool, info in analysis.items():
        status_str = STATUS_ICONS.get(info["status"], info["status"])
        hint = ""
        if info["status"] == "ok" and info.get("needs_upgrade"):
            hint = f"  {_YELLOW}(upgrade to {info['recommended']} recommended){_RESET}"
        print(f"  {tool:<10}  {status_str}{hint}")

    print(f"\n{_BOLD}{'-' * 64}{_RESET}")
    print(f"{_BOLD}  RECOMMENDATIONS{_RESET}")
    print(f"{_BOLD}{'-' * 64}{_RESET}")
    recs = generate_recommendations(analysis)
    print(format_recommendations_cli(recs))
    print()


def cmd_serve(_args):
    try:
        from api import create_app
        app = create_app()
        print(f"\n{_GREEN}Starting DevGuard API server on http://localhost:5000{_RESET}\n")
        app.run(debug=True, port=5000)
    except ImportError as e:
        print(f"{_RED}Flask not installed. Run: pip install flask flask-cors{_RESET}")
        print(e)


def cmd_projects(_args):
    projects = list_projects()
    if not projects:
        print(f"\n{_YELLOW}No projects registered yet.{_RESET}")
        print(f"  Add one: python cli.py add-project <folder-path>\n")
        return
    print(f"\n{_BOLD}  Registered Projects{_RESET}")
    print(f"  {'-' * 50}")
    for p in projects:
        print(f"  [{p['id']}] {_BOLD}{p['name']}{_RESET}")
        print(f"         Path: {p['path']}")
        if p.get("description"):
            print(f"         {_DIM}{p['description']}{_RESET}")
        print()


def cmd_add_project(args):
    path = args.path
    try:
        proj = add_project(path)
        print(f"\n{_GREEN}Project registered!{_RESET}")
        print(f"  ID:   {proj['id']}")
        print(f"  Name: {proj['name']}")
        print(f"  Path: {proj['path']}")
        print(f"\nRun report: python cli.py report --project \"{path}\"\n")
    except FileNotFoundError as exc:
        print(f"\n{_RED}Error: {exc}{_RESET}\n")
        sys.exit(1)


def cmd_export(args):
    path = getattr(args, "project", None) or os.getcwd()
    name = getattr(args, "name", "") or ""
    description = getattr(args, "description", "") or ""
    overwrite = getattr(args, "overwrite", False)

    print(f"\n{_CYAN}{_BOLD}Scanning your system...{_RESET}\n")
    scan = run_scan()

    for k, v in scan.items():
        if k in ("python", "node", "npm", "git"):
            icon = "[OK]" if v else "[NOT FOUND]"
            print(f"  {_GREEN if v else _YELLOW}{icon}{_RESET}  {k:<10} {v or 'not detected'}")

    print()
    try:
        created = export_snapshot(
            scan_result=scan,
            folder_path=path,
            project_name=name,
            project_description=description,
            overwrite=overwrite,
        )
        print(f"{_GREEN}Snapshot exported to:{_RESET}")
        print(f"  {created}")
        print(f"\n{_DIM}Share this devguard.json with your team.")
        print(f"They run: python cli.py fix --project \"{path}\"{_RESET}\n")
    except FileExistsError as exc:
        print(f"{_YELLOW}{exc}{_RESET}")
        print(f"{_DIM}Use --overwrite to replace it.{_RESET}\n")
        sys.exit(1)


def cmd_init(args):
    path = args.path or os.getcwd()
    try:
        created = init_project_config(path)
        print(f"\n{_GREEN}Created {created}{_RESET}")
        print(f"  Edit it to match your project's requirements, then share with your team.\n")
    except FileExistsError as exc:
        print(f"\n{_YELLOW}{exc}{_RESET}\n")
        sys.exit(1)


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------

def _add_project_flag(p):
    p.add_argument(
        "--project", "-p",
        metavar="PATH",
        default=None,
        help="Path to a project folder containing devguard.json",
    )


def main():
    parser = argparse.ArgumentParser(
        prog="devguard",
        description="DevGuard - automated developer environment scanner & fixer",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # Global pipeline commands (all accept --project)
    for name, help_text in [
        ("scan",      "Print raw system scan JSON"),
        ("analyze",   "Scan and analyze environment"),
        ("recommend", "Generate fix recommendations"),
        ("fix",       "Run full pipeline with auto-fix"),
        ("report",    "Show full pretty report"),
    ]:
        p = sub.add_parser(name, help=help_text)
        _add_project_flag(p)

    sub.add_parser("serve",    help="Start the Flask API server")
    sub.add_parser("projects", help="List all registered projects")

    add_p = sub.add_parser("add-project", help="Register a project by folder path")
    add_p.add_argument("path", help="Path to the project folder")

    export_p = sub.add_parser(
        "export",
        help="Snapshot this machine's environment into a devguard.json",
    )
    export_p.add_argument(
        "--project", "-p", metavar="PATH", default=None,
        help="Target project folder (default: current directory)",
    )
    export_p.add_argument(
        "--name", "-n", metavar="NAME", default="",
        help="Project name to embed in devguard.json",
    )
    export_p.add_argument(
        "--description", "-d", metavar="DESC", default="",
        help="Short description to embed in devguard.json",
    )
    export_p.add_argument(
        "--overwrite", action="store_true",
        help="Overwrite an existing devguard.json",
    )

    init_p = sub.add_parser("init", help="Create a starter devguard.json in a folder")
    init_p.add_argument("path", nargs="?", default=None,
                        help="Folder path (default: current directory)")

    args = parser.parse_args()
    handlers = {
        "scan":        cmd_scan,
        "analyze":     cmd_analyze,
        "recommend":   cmd_recommend,
        "fix":         cmd_fix,
        "report":      cmd_report,
        "serve":       cmd_serve,
        "projects":    cmd_projects,
        "add-project": cmd_add_project,
        "init":        cmd_init,
        "export":      cmd_export,
    }
    handlers[args.command](args)


if __name__ == "__main__":
    main()
