"""BirdNET V3.0 wrapper shared by proc_recordings.py and species_list.py.

Combines the acoustic model with BirdNET's geographic model, so that only
birds expected at the recording location and time of year are reported.

The models (about 360 MB) are downloaded into birdnet's cache on first use.
birdnet is imported when a model is first needed, not with this module.

D. Q. McDonald — December 2026
"""
import calendar
import csv
import math
import unicodedata
from datetime import datetime

# Recording location: Christchurch, New Zealand
LONGITUDE = 172.72602916819974
LATITUDE = -43.62674558206582

MODEL_VERSION = "3.0"

# Lowest geographic score at which a species counts as expected. The same
# value birdnetlib used for BirdNET V2.4.
LOCATION_THRESHOLD = 0.03

# V3.0 renamed some birds. Keep the names used by the V2.4 databases and the
# files in bird_photos/, so species filters and photos work with both.
# Kererū is a local preference; the V2.4 databases have none.
COMMON_NAMES = {
    "Anser anser": "Graylag Goose",
    "Anthus novaeseelandiae": "Australasian Pipit",
    "Chalcites lucidus": "Shining Bronze-Cuckoo",
    "Columba livia": "Rock Pigeon",
    "Fringilla coelebs": "Common Chaffinch",
    "Gerygone igata": "Gray Gerygone",
    "Hemiphaga novaeseelandiae": "Kererū",
    "Phasianus colchicus": "Ring-necked Pheasant",
    "Sturnus vulgaris": "European Starling",
    "Turdus merula": "Eurasian Blackbird",
}


def week_48(dt: datetime) -> int:
    """Return the week of the year on BirdNET's scale of 48 weeks per year."""
    days_in_year = 366 if calendar.isleap(dt.year) else 365
    return math.ceil(dt.timetuple().tm_yday / days_in_year * 48)


def fold_name(name: str) -> str:
    """Return a name for searching: lower case, without macrons or accents."""
    return "".join(c for c in unicodedata.normalize("NFD", name.lower())
                   if not unicodedata.combining(c))


def split_label(label: str) -> (str, str):
    """Split a BirdNET label into (scientific name, common name)."""
    scientific, _, common = label.partition("_")
    return scientific, COMMON_NAMES.get(scientific, common)


def load_bird_labels(acoustic_model) -> set:
    """Return the labels of the acoustic model's classes that are birds.

    V3.0 also recognises insects, frogs, mammals and other sounds. The class
    of each label is only given in the label table birdnet downloads with
    the model.
    """
    version_dir = acoustic_model.model_path.parent.parent
    tables = sorted(version_dir.glob("labels_raw*.csv"))
    if not tables:
        raise RuntimeError(f"BirdNET label table not found in {version_dir}")
    with open(tables[-1], encoding="utf-8-sig", newline="") as f:
        birds = {row["scientific_name"] for row in csv.DictReader(f)
                 if row["taxon_group"] == "Aves"}
    return {label for label in acoustic_model.species_list
            if label.partition("_")[0] in birds}


class BirdAnalyzer:
    """Detects the birds in recordings. Use it in a with block.

    birdnet runs the model in worker processes, which start on entering the
    block and are reused for every recording. They import the main script
    again, so that script needs an ``if __name__ == "__main__":`` guard.
    """

    def __init__(self, confidence: float = 0.25):
        import birdnet  # pylint: disable=import-outside-toplevel

        acoustic = birdnet.load("acoustic", MODEL_VERSION, "onnx")
        self._geo = birdnet.load("geo", MODEL_VERSION, "onnx")
        self._birds = load_bird_labels(acoustic)
        self._expected = {}
        self._session = acoustic.predict_session(
            top_k=None, default_confidence_threshold=confidence
        )

    def __enter__(self):
        self._session.__enter__()
        return self

    def __exit__(self, *args):
        return self._session.__exit__(*args)

    def expected_species(self, dt: datetime, threshold: float = LOCATION_THRESHOLD) -> set:
        """Return the labels of the birds expected at the location on a date."""
        key = (week_48(dt), threshold)
        if key not in self._expected:
            result = self._geo.predict(
                LATITUDE, LONGITUDE, week=key[0], min_confidence=threshold
            )
            self._expected[key] = result.to_set() & self._birds
        return self._expected[key]

    def detect(self, filename: str, dt: datetime) -> list:
        """Return the detections in a recording made at dt, in time order.

        Raises OSError if the file cannot be read as audio; birdnet itself
        only returns an empty result for such a file.
        """
        result = self._session.run(filename)
        if result.get_unprocessed_files():
            raise OSError("not readable as audio")

        expected = self.expected_species(dt)
        detections = []
        for row in result.to_dataframe().itertuples(index=False):
            if row.species_name not in expected:
                continue
            scientific, common = split_label(row.species_name)
            detections.append({
                "common_name": common,
                "scientific_name": scientific,
                # float(): sqlite3 stores numpy floats as blobs
                "start_time": float(row.start_time),
                "end_time": float(row.end_time),
                "confidence": float(row.confidence),
            })
        detections.sort(key=lambda d: (d["start_time"], -d["confidence"]))
        return detections
