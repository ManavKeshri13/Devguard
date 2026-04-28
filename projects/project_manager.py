"""
projects/project_manager.py
----------------------------
Manages per-project devguard.json configs.

Each project is a folder containing a devguard.json file like:

{
  "name": "My App",
  "description": "Requires Node 20 and Python 3.11",
  "requirements": {
    "python": { "min_version": "3.11.0", "recommended": "3.12.0" },
    "node":   { "min_version": "20.0.0", "recommended": "20.0.0" },
    "npm":    { "min_version": "10.0.0" },
    "git":    { "min_version": "2.30.0" }
  }
}

Registered projects are persisted to ~/.devguard/projects.json
so they survive restarts.
"""

import json
import os
import uuid
from pathlib import Path
from typing import Optional

# Where we persist the list of registered projects
_DEVGUARD_HOME = Path.home() / ".devguard"
_REGISTRY_FILE = _DEVGUARD_HOME / "projects.json"

# Name of the per-project config file developers put in their repo
PROJECT_CONFIG_FILENAME = "devguard.json"


# ---------------------------------------------------------------------------
# Registry helpers
# ---------------------------------------------------------------------------

def _ensure_home() -> None:
    _DEVGUARD_HOME.mkdir(parents=True, exist_ok=True)


def _load_registry() -> list[dict]:
    """Return the list of registered project dicts from disk."""
    _ensure_home()
    if not _REGISTRY_FILE.exists():
        return []
    try:
        with open(_REGISTRY_FILE, "r", encoding="utf-8") as fh:
            data = json.load(fh)
            return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def _save_registry(projects: list[dict]) -> None:
    _ensure_home()
    with open(_REGISTRY_FILE, "w", encoding="utf-8") as fh:
        json.dump(projects, fh, indent=2)


# ---------------------------------------------------------------------------
# devguard.json schema helpers
# ---------------------------------------------------------------------------

def _read_project_config(folder_path: str) -> dict:
    """
    Read and validate devguard.json from *folder_path*.
    Returns the parsed dict or raises FileNotFoundError / ValueError.
    """
    config_path = Path(folder_path) / PROJECT_CONFIG_FILENAME
    if not config_path.exists():
        raise FileNotFoundError(
            f"No {PROJECT_CONFIG_FILENAME} found in '{folder_path}'.\n"
            f"Create one or use: python cli.py init --project \"{folder_path}\""
        )
    with open(config_path, "r", encoding="utf-8") as fh:
        data = json.load(fh)

    if "requirements" not in data:
        raise ValueError(
            f"{PROJECT_CONFIG_FILENAME} in '{folder_path}' is missing the 'requirements' key."
        )
    return data


def project_config_to_rules(config: dict) -> dict:
    """
    Convert a devguard.json 'requirements' block into the same shape
    as analyzer/rules.json so the existing analyzer works unchanged.
    """
    rules: dict = {}
    for tool, spec in config.get("requirements", {}).items():
        rules[tool] = {
            "min_version":   spec.get("min_version", "0.0.0"),
            "recommended":   spec.get("recommended", spec.get("min_version", "0.0.0")),
            "required":      spec.get("required", False),
        }
    return rules


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def list_projects() -> list[dict]:
    """Return all registered projects (lightweight — no disk scanning)."""
    return _load_registry()


def add_project(folder_path: str) -> dict:
    """
    Register a project folder. Reads its devguard.json, assigns an ID,
    and saves to the registry.

    Returns the project dict:
    {
        "id":          "abc123",
        "path":        "C:/Users/me/myapp",
        "name":        "My App",
        "description": "...",
        "requirements": { ... }
    }
    """
    folder_path = str(Path(folder_path).resolve())
    config = _read_project_config(folder_path)

    registry = _load_registry()

    # Avoid duplicates — update in place if path already registered
    for proj in registry:
        if proj["path"] == folder_path:
            proj.update({
                "name":         config.get("name", Path(folder_path).name),
                "description":  config.get("description", ""),
                "requirements": config.get("requirements", {}),
            })
            _save_registry(registry)
            return proj

    proj = {
        "id":           str(uuid.uuid4())[:8],
        "path":         folder_path,
        "name":         config.get("name", Path(folder_path).name),
        "description":  config.get("description", ""),
        "requirements": config.get("requirements", {}),
    }
    registry.append(proj)
    _save_registry(registry)
    return proj


def remove_project(project_id: str) -> bool:
    """Remove a project by ID. Returns True if found and removed."""
    registry = _load_registry()
    new_registry = [p for p in registry if p["id"] != project_id]
    if len(new_registry) == len(registry):
        return False
    _save_registry(new_registry)
    return True


def get_project(project_id: str) -> Optional[dict]:
    """Return a single project dict by ID, or None."""
    for p in _load_registry():
        if p["id"] == project_id:
            return p
    return None


def get_project_rules(project_id: str) -> dict:
    """
    Return analyzer-compatible rules dict for the given project ID.
    Raises KeyError if the project isn't registered.
    """
    proj = get_project(project_id)
    if proj is None:
        raise KeyError(f"Project '{project_id}' not found in registry.")
    return project_config_to_rules(proj)


# ---------------------------------------------------------------------------
# Init helper — create a starter devguard.json
# ---------------------------------------------------------------------------

STARTER_CONFIG = {
    "name": "My Project",
    "description": "Add a description of your project here.",
    "requirements": {
        "python": {"min_version": "3.9.0",  "recommended": "3.12.0", "required": True},
        "node":   {"min_version": "18.0.0", "recommended": "20.0.0", "required": False},
        "npm":    {"min_version": "9.0.0",  "recommended": "10.0.0", "required": False},
        "git":    {"min_version": "2.30.0", "recommended": "2.43.0", "required": True},
    },
}


def init_project_config(folder_path: str, overwrite: bool = False) -> str:
    """
    Write a starter devguard.json into *folder_path*.
    Returns the path of the created file.
    """
    config_path = Path(folder_path) / PROJECT_CONFIG_FILENAME
    if config_path.exists() and not overwrite:
        raise FileExistsError(
            f"{PROJECT_CONFIG_FILENAME} already exists at '{config_path}'. "
            "Use overwrite=True to replace it."
        )
    Path(folder_path).mkdir(parents=True, exist_ok=True)
    with open(config_path, "w", encoding="utf-8") as fh:
        json.dump(STARTER_CONFIG, fh, indent=2)
    return str(config_path)


# ---------------------------------------------------------------------------
# Export — capture this machine's environment as a devguard.json snapshot
# ---------------------------------------------------------------------------

# Tools we know how to detect (must match scanner output keys)
_KNOWN_TOOLS = ["python", "node", "npm", "git"]

# Whether each tool is considered "required" in an export by default
_TOOL_REQUIRED = {
    "python": True,
    "node":   False,
    "npm":    False,
    "git":    True,
}


def export_snapshot(
    scan_result: dict,
    folder_path: str,
    project_name: str = "",
    project_description: str = "",
    overwrite: bool = False,
    tools: list[str] | None = None,
) -> str:
    """
    Scan the current machine and write a devguard.json snapshot into
    *folder_path* that records the EXACT versions detected.

    Your teammate clones your repo, runs DevGuard, and their machine is
    checked against this snapshot — so they match your exact working state.

    Parameters
    ----------
    scan_result     : dict  Output of scanner.system_scan.run_scan()
    folder_path     : str   Directory to write devguard.json into
    project_name    : str   Human-readable project name (defaults to folder name)
    project_description : str  Optional description line
    overwrite       : bool  If False, raises FileExistsError when file already exists
    tools           : list  Subset of tools to include (default: all detected)

    Returns
    -------
    str  Path of the written devguard.json file
    """
    import datetime

    config_path = Path(folder_path) / PROJECT_CONFIG_FILENAME
    if config_path.exists() and not overwrite:
        raise FileExistsError(
            f"{PROJECT_CONFIG_FILENAME} already exists in '{folder_path}'. "
            "Pass overwrite=True to replace it, or use the --overwrite flag."
        )

    Path(folder_path).mkdir(parents=True, exist_ok=True)

    name = project_name or Path(folder_path).name
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    os_label = scan_result.get("os", "unknown")

    description = project_description or (
        f"Environment snapshot exported from {os_label} on {timestamp}. "
        "Generated by DevGuard — do not edit min_version manually."
    )

    selected_tools = tools or _KNOWN_TOOLS
    requirements: dict = {}

    for tool in selected_tools:
        version = scan_result.get(tool)
        if version is None:
            # Tool not found on exporting machine — skip it
            continue
        requirements[tool] = {
            "min_version": version,          # exact version that works for you
            "recommended": version,          # same — your version IS the target
            "required":    _TOOL_REQUIRED.get(tool, False),
        }

    config = {
        "name":         name,
        "description":  description,
        "exported_from": {
            "os":         scan_result.get("os"),
            "os_version": scan_result.get("os_version"),
            "arch":       scan_result.get("arch"),
            "exported_at": timestamp,
        },
        "requirements": requirements,
    }

    with open(config_path, "w", encoding="utf-8") as fh:
        json.dump(config, fh, indent=2)

    return str(config_path)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        p = add_project(sys.argv[1])
        print(json.dumps(p, indent=2))
    else:
        print(json.dumps(list_projects(), indent=2))

