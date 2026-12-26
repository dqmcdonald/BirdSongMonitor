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


# Added to the names of databases holding BirdNET V3.0 detections. V3.0 scores
# are not comparable with those of V2.4, whose databases are named <site>.db.
DB_SUFFIX = "_v3"


def site_stem(db_name) -> str:
    """Return a database path without its extension and DB_SUFFIX."""
    return os.path.splitext(str(db_name))[0].removesuffix(DB_SUFFIX)


def default_recordings_dir(db_name) -> str:
    """Return the recordings directory a database was created from."""
    stem = os.path.splitext(str(db_name))[0]
    # A site directory may itself be called <something>_v3.
    return stem if os.path.isdir(stem) else site_stem(db_name)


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


def resolve_db(path_str: str, data_dir) -> str:
    """Resolve a database path, also accepting a bare site name.

    A name with no such file, like "ranui", means the site's V3.0 database
    if there is one, otherwise its V2.4 database.
    """
    path = resolve(path_str, data_dir)
    if not os.path.isfile(path):
        for suffix in (DB_SUFFIX + ".db", ".db"):
            db = resolve(path_str.rstrip("/") + suffix, data_dir)
            if os.path.isfile(db):
                return db
    return path
