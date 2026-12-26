"""Unit tests for birdnet_model.py. The BirdNET models are replaced by stand-ins."""
import os
import sys
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock

import pandas as pd
import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

import birdnet_model  # noqa: E402

BLACKBIRD = "Turdus merula_Common Blackbird"
SILVEREYE = "Zosterops lateralis_Silvereye"
SPARROW = "Zonotrichia albicollis_White-throated Sparrow"
DOG = "Canis familiaris_Domestic Dog"


@pytest.mark.parametrize("dt,week", [
    (datetime(2026, 1, 1), 1),
    (datetime(2026, 12, 31), 48),
    (datetime(2028, 12, 31), 48),
    (datetime(2026, 3, 12), 10),
])
def test_week_48(dt, week):
    assert birdnet_model.week_48(dt) == week


def test_split_label_keeps_existing_names():
    assert birdnet_model.split_label(BLACKBIRD) == ("Turdus merula", "Eurasian Blackbird")
    assert birdnet_model.split_label(SILVEREYE) == ("Zosterops lateralis", "Silvereye")


def test_kereru_name_and_search():
    label = "Hemiphaga novaeseelandiae_New Zealand Pigeon"
    assert birdnet_model.split_label(label)[1] == "Kererū"
    assert birdnet_model.fold_name("Kererū") == birdnet_model.fold_name("KERERU") == "kereru"


@pytest.fixture(name="acoustic")
def _acoustic(tmp_path):
    (tmp_path / "onnx").mkdir()
    (tmp_path / "labels_raw-1.csv").write_text(
        "scientific_name,taxon_group\nTurdus merula,Aves\nZosterops lateralis,Aves\n"
        "Zonotrichia albicollis,Aves\nCanis familiaris,Mammalia\n", encoding="utf-8")
    return SimpleNamespace(
        model_path=tmp_path / "onnx" / "model.onnx",
        species_list=[BLACKBIRD, SILVEREYE, SPARROW, DOG],
        predict_session=MagicMock(),
    )


@pytest.fixture(name="analyzer")
def _analyzer(acoustic, monkeypatch):
    geo = MagicMock()
    # The dog is expected here, the sparrow is not.
    geo.predict.return_value.to_set.return_value = {BLACKBIRD, SILVEREYE, DOG}
    fake = SimpleNamespace(load=lambda kind, *_: acoustic if kind == "acoustic" else geo)
    monkeypatch.setitem(sys.modules, "birdnet", fake)
    return birdnet_model.BirdAnalyzer(0.4)


def _set_result(acoustic, rows, unprocessed=()):
    result = MagicMock()
    result.get_unprocessed_files.return_value = set(unprocessed)
    result.to_dataframe.return_value = pd.DataFrame(
        rows, columns=["start_time", "end_time", "species_name", "confidence"]
    ).astype({"start_time": "float32", "end_time": "float32", "confidence": "float32"})
    acoustic.predict_session.return_value.run.return_value = result


def test_missing_label_table_raises(acoustic):
    next(acoustic.model_path.parent.parent.glob("labels_raw*")).unlink()
    with pytest.raises(RuntimeError, match="label table"):
        birdnet_model.load_bird_labels(acoustic)


def test_session_reports_all_species_above_confidence(analyzer, acoustic):
    assert analyzer is not None
    acoustic.predict_session.assert_called_once_with(
        top_k=None, default_confidence_threshold=0.4)


def test_detect_filters_and_sorts(analyzer, acoustic):
    _set_result(acoustic, [
        (3, 6, SILVEREYE, 0.5), (0, 3, SPARROW, 0.9), (0, 3, DOG, 0.8), (0, 3, BLACKBIRD, 0.75),
    ])
    detections = analyzer.detect("x.WAV", datetime(2026, 3, 12))
    assert detections == [
        {"common_name": "Eurasian Blackbird", "scientific_name": "Turdus merula",
         "start_time": 0.0, "end_time": 3.0, "confidence": 0.75},
        {"common_name": "Silvereye", "scientific_name": "Zosterops lateralis",
         "start_time": 3.0, "end_time": 6.0, "confidence": 0.5},
    ]
    assert all(type(d["confidence"]) is float for d in detections)


def test_detect_raises_for_unreadable_file(analyzer, acoustic):
    _set_result(acoustic, [], unprocessed=["x.WAV"])
    with pytest.raises(OSError):
        analyzer.detect("x.WAV", datetime(2026, 3, 12))
