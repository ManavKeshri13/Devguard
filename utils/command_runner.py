"""
utils/command_runner.py
-----------------------
Thin, safe wrapper around subprocess.  Every module uses this
instead of calling subprocess directly so error handling is
consistent and testable.
"""

import subprocess
import shlex
import platform
from typing import Optional


def run_command(command: str, timeout: int = 30) -> dict:
    """
    Run a shell command and return a structured result dict.

    Parameters
    ----------
    command : str
        The command string to execute (e.g. "python --version").
    timeout : int
        Seconds before the command is forcefully terminated.

    Returns
    -------
    dict with keys:
        success  (bool)   – True if return-code == 0
        stdout   (str)    – captured standard output (stripped)
        stderr   (str)    – captured standard error  (stripped)
        returncode (int)  – raw process return code
        error    (str|None) – human-readable error message if something went wrong
    """
    result = {
        "success": False,
        "stdout": "",
        "stderr": "",
        "returncode": -1,
        "error": None,
    }

    # On Windows we need shell=True for built-in commands; on POSIX we split.
    is_windows = platform.system() == "Windows"

    try:
        proc = subprocess.run(
            command if is_windows else shlex.split(command),
            shell=is_windows,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        result["stdout"] = proc.stdout.strip()
        result["stderr"] = proc.stderr.strip()
        result["returncode"] = proc.returncode
        result["success"] = proc.returncode == 0
    except FileNotFoundError:
        result["error"] = f"Command not found: '{command.split()[0]}'"
    except subprocess.TimeoutExpired:
        result["error"] = f"Command timed out after {timeout}s: '{command}'"
    except Exception as exc:  # noqa: BLE001
        result["error"] = f"Unexpected error running '{command}': {exc}"

    return result


def command_exists(name: str) -> bool:
    """Return True if *name* is available on PATH."""
    check_cmd = f"where {name}" if platform.system() == "Windows" else f"which {name}"
    res = run_command(check_cmd)
    return res["success"]
