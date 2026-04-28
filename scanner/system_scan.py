"""
scanner/system_scan.py
----------------------
Orchestrates all individual checkers and merges results into a
single JSON-serialisable dict that the rest of the pipeline
consumes.
"""

import platform
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from scanner.check_python import check_python
from scanner.check_node import check_node
from scanner.check_git import check_git


def run_scan() -> dict:
    """
    Collect system environment data.

    Returns
    -------
    {
        "os":      "Windows",
        "os_version": "10.0.22631",
        "arch":    "AMD64",
        "python":  "3.11.5",   # None if not found
        "node":    "20.11.0",  # None if not found
        "npm":     "10.2.4",   # None if not found
        "git":     "2.43.0"    # None if not found
    }
    """
    scan_result: dict = {
        "os": platform.system(),
        "os_version": platform.version(),
        "arch": platform.machine(),
    }

    scan_result.update(check_python())
    scan_result.update(check_node())
    scan_result.update(check_git())

    return scan_result


if __name__ == "__main__":
    print(json.dumps(run_scan(), indent=2))
