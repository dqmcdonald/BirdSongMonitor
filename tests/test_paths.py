"""Unit tests for the database naming rules in paths.py and their users."""
import json
import os
import sys

import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

import paths  # noqa: E402
import upload_to_inaturalist  # noqa: E402


@pytest.mark.parametrize("db", ["ranui.db", "ranui_v3.db"])
def test_default_recordings_dir(tmp_path, db):
    (tmp_path / "ranui").mkdir()
    assert paths.default_recordings_dir(tmp_path / db) == str(tmp_path / "ranui")


def test_site_named_like_the_suffix(tmp_path):
    (tmp_path / "ranui_v3").mkdir()
    assert paths.default_recordings_dir(tmp_path / "ranui_v3.db") == str(tmp_path / "ranui_v3")


@pytest.mark.parametrize("db", ["ranui.db", "ranui_v3.db"])
def test_location_found_for_both_databases(tmp_path, monkeypatch, db):
    locations = tmp_path / "locations.json"
    locations.write_text(json.dumps({"ranui": {"lat": 1.0, "lon": 2.0}}), encoding="utf-8")
    monkeypatch.setattr(upload_to_inaturalist, "LOCATIONS_FILE", str(locations))
    assert upload_to_inaturalist.load_location(db, None, None) == (1.0, 2.0, "ranui")
