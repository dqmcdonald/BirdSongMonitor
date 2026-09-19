"""Shared default data directory for the BirdSongMonitor scripts.

Recordings, databases, bird photos, and other local data used to live
alongside the code in this repo. They now default to a directory outside
the repo so a site name like "ranui" or a database like "ranui.db" resolves
the same way regardless of the current working directory. Override the
location with the BIRDSONG_DATA_DIR environment variable.

D. Q. McDonald — September 2026
"""
import os
from pathlib import Path

DATA_DIR = Path(os.environ.get("BIRDSONG_DATA_DIR", "~/Documents/BirdSongMonitorData")).expanduser()


def resolve(path_str: str, data_dir) -> str:
    """Resolve a user-supplied path against data_dir.

    An absolute path, or a relative path that already exists relative to
    the current directory, is returned unchanged (so old habits and
    one-off paths elsewhere still work). Anything else — typically a bare
    site name or database filename — is looked up inside data_dir.
    """
    p = Path(path_str)
    if p.is_absolute() or p.exists():
        return str(p)
    return str(Path(data_dir) / p)
