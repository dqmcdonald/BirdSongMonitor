# BirdSongMonitor

Python scripts for processing bird song recordings captured at sunrise, sunset, and noon using a custom hardware recorder (Teensy 3.6 + MEMS microphone). Recordings are analysed with [BirdNET](https://github.com/birdnet-team/birdnet) V3.0 via the `birdnet` Python library and results stored in SQLite databases.

Location is hardcoded for Christchurch, New Zealand.

## Dependencies

```
pip install -r requirements.txt
```

The BirdNET V3.0 models (about 360 MB) are downloaded the first time they are needed.

- `birdnet` — BirdNET models
- `matplotlib` — plotting
- `numpy` — array operations (used by `plot_detections.py`)
- `Pillow` (`PIL`) — bird photo handling in `plot_detections.py`
- `requests` — Wikipedia image fallback in `plot_detections.py`
- `tqdm` — progress bar in `proc_recordings.py`

## Scripts

### `proc_recordings.py` — process recordings

Runs BirdNET on every `.WAV` file in a directory and stores detections in a SQLite database named after the directory (`<dirname>_v3.db`), created in the data directory (`~/Documents/BirdSongMonitorData`, or `BIRDSONG_DATA_DIR` if set). Only birds that BirdNET expects near Christchurch at that time of year are stored. Already-processed files are skipped automatically. Once all new files are processed, a summary report lists every detected species at or above the reporting confidence, sorted from least to most common across the database, and highlights (`*`) those in the bottom quartile of occurrence — the rarest species.

```
python proc_recordings.py <directory> [-c CONFIDENCE] [-r REPORT_CONFIDENCE]
```

| Option | Default | Description |
|--------|---------|-------------|
| `directory` | (required) | Directory of WAV recordings |
| `-c`, `--confidence` | `0.25` | Minimum BirdNET confidence threshold |
| `-r`, `--report-confidence` | `0.7` | Confidence threshold for the post-run detection report |

### `query_detections.py` — query a database

Lists detected species and their counts, with optional filtering. Use `-a` to dump every individual detection row. Use `-s` to drill into a specific species, `--play` to listen to each detection via `afplay` (macOS only), or `--extract` to save each matching audio segment as its own WAV file. Multiple stat flags can be combined in one run.

```
python query_detections.py <db_name.db> [options]
```

| Option | Default | Description |
|--------|---------|-------------|
| `db_name` | (required) | Path to the SQLite database |
| `-c`, `--confidence` | `0.75` | Minimum confidence threshold |
| `-e`, `--event` | (all) | Filter by event: `Sunrise`, `Sunset`, or `Day` |
| `-s`, `--species` | (all) | Show detailed rows for a single species; accepts partial names, ignoring case and macrons — prompts if ambiguous |
| `-a`, `--all` | off | Dump every detection row |
| `--from DATE` | (none) | Start date inclusive (`DD/MM/YYYY`) |
| `--to DATE` | (none) | End date inclusive (`DD/MM/YYYY`) |
| `-p`, `--play` | off | Play audio for each detection (requires `-s`; macOS only) |
| `--extract` | off | Extract each matching detection as an individual WAV file |
| `--extract-dir DIR` | `extracted/` | Output directory for extracted WAV files |
| `--recordings-dir DIR` | `<site>/` | Directory containing WAV files (for `--play` and `--extract`) |

**Statistics flags** (all respect `-c`, `-e`, `-s`, `--from`, `--to`):

| Option | Description |
|--------|-------------|
| `-A`, `--avg` | Average detections per day per species, sorted by rate descending |
| `-m`, `--monthly` | With `--avg`: pivot the averages by calendar month |
| `--first-last` | First and last detection date per species, sorted by first seen |
| `--conf-stats` | Min / max / mean confidence score per species, sorted by mean descending |
| `--life-list` | Species grouped by the date first detected; `*` marks species seen on only one day |
| `--cooccur` | Top 20 species pairs co-occurring in the same recording file; with `-s`, lists all species sharing files with that species |
| `--streaks` | Longest consecutive-day detection streak and longest gap between detection days per species |
| `--rarity` | Species ranked from least to most common, with total detections, observation days, and share of all detections; `*` marks the rarest quartile |

### `plot_detections.py` — visualise detections

Generates PNG charts from a database. Six chart types are available via `--plot`.

```
python plot_detections.py <db_name.db> [options]
```

| Option | Default | Description |
|--------|---------|-------------|
| `db_name` | (required) | Path to the SQLite database |
| `--plot TYPE` | `daily` | Chart type — see below |
| `-c`, `--confidence` | `0.75` | Minimum confidence threshold |
| `-e`, `--event` | `All` | Filter by event: `All`, `Sunrise`, `Sunset`, `Day` |
| `-s`, `--species` | (all) | Limit to a single species; accepts partial names, ignoring case and macrons — prompts if ambiguous |
| `-n`, `--top-n` | `20` | Number of species for heatmap / topn / confidence / events plots |
| `-o`, `--output` | `<db_stem>[_<plot>].png` | Output PNG path |
| `--cmap` | `YlOrRd` | Matplotlib colormap for heatmap and co-occurrence plots, or qualitative palette for multi-species daily bars (e.g. `tab10`, `Set1`, `Dark2`) |
| `--site NAME` | (db filename) | Site name for plot titles |
| `--from DATE` | (none) | Start date inclusive |
| `--to DATE` | (none) | End date inclusive |

**Chart types (`--plot`):**

| Type | Description |
|------|-------------|
| `daily` | Stacked bar chart of detections per day (default) |
| `heatmap` | Species × hour-of-day detection heatmap |
| `confidence` | Confidence score histograms per species |
| `accumulation` | Cumulative unique-species count over time |
| `topn` | Horizontal bar chart of top-N species by total detections |
| `events` | Grouped bar chart comparing detections across recording events |
| `cooccurrence` | Symmetric species × species heatmap of how often each pair was detected in the same recording file; diagonal shows per-species file count |

For a single-species `daily` plot, a photo is inset from `bird_photos/<Species_Name>.png` or fetched from Wikipedia if no local file exists. Fetched photos are saved in `bird_photos/` in the data directory, so each is downloaded only once.

### `gui_plot_detections.py` — interactive plot GUI

Tkinter-based GUI for exploring detections interactively. Provides the same seven chart types as `plot_detections.py` in a tabbed window, with live controls and a Save button to export the current plot.

```
python gui_plot_detections.py [db_name.db] [options]
```

| Option | Default | Description |
|--------|---------|-------------|
| `db_name` | (none) | Database to open on launch, or a site name such as `ranui` for its `_v3.db` database (or the V2.4 one if there is no other); can also be selected via Browse |
| `-c`, `--confidence` | `0.75` | Initial confidence threshold |
| `-e`, `--event` | `All` | Initial event filter |
| `-s`, `--species` | (all) | Initial species filter (partial match supported) |
| `--site NAME` | (db filename) | Initial site label for plot titles |

**Controls:**

| Control | Description |
|---------|-------------|
| Database / Browse | Path to the SQLite database |
| Confidence | Slider (0–1) filtering detections by minimum BirdNET score |
| Event | Filter by recording event: All, Sunrise, Sunset, or Day |
| Species | Scrollable multi-select listbox populated from the database — select one or more species to filter plots |
| From / To | Date range filter (`DD/MM/YYYY`) |
| Site | Label shown in plot titles |
| Top-N | Number of species for heatmap, confidence, top-N, and events charts |
| Plot / Save | Manually regenerate or export the current chart |
| Extract… | Extract all detections currently shown in the plot as individual WAV clips, saved to a chosen directory |
| iNaturalist… | Upload detections for the selected species to iNaturalist — one observation per day; supports dry-run preview and optional audio clip attachment |

**Appearance group** (controls enabled only when relevant to the active tab):

| Control | Applies to |
|---------|-----------|
| Color | Single-species daily bars, accumulation line, top-N bars |
| Line width | Accumulation step-line thickness |
| Palette / Colormap | Qualitative colour palette for multi-species daily bars (labelled **Palette**); sequential colormap for heatmap and co-occurrence plots (labelled **Colormap**) — the control and its option list swap automatically when switching tabs |
| Style | Matplotlib style sheet applied to all plots |

Plots regenerate automatically on tab switch, database selection, colormap change, color pick, linewidth adjustment, and style change.

The daily chart marks days within the selected date range that have no recordings with a small grey indicator, distinguishing days with zero detections from days that were simply not recorded.

### `upload_to_inaturalist.py` — upload detections to iNaturalist

Uploads BirdNET detections to [iNaturalist](https://www.inaturalist.org) as audio observations. One observation is created per date per species, using the highest-confidence detection of the day for the timestamp. Optionally attaches the best detection as an audio clip.

Requires an iNaturalist API token from `https://www.inaturalist.org/users/api_token`, stored in the `INATURALIST_TOKEN` environment variable or passed via `--token`.

Per-database locations are read from `locations.json` (see below). Falls back to the default Christchurch coordinates if the database name is not found.

```
python upload_to_inaturalist.py <db_name.db> -s <species> [options]
```

| Option | Default | Description |
|--------|---------|-------------|
| `db_name` | (required) | Path to the SQLite database |
| `-s`, `--species` | (required) | Common name of species to upload |
| `-d`, `--date` | (all dates) | Restrict to a single date (`DD/MM/YYYY` or `YYYY-MM-DD`) |
| `-c`, `--confidence` | `0.75` | Minimum confidence threshold |
| `--lat` | (from `locations.json`) | Latitude override |
| `--lon` | (from `locations.json`) | Longitude override |
| `--token` | `$INATURALIST_TOKEN` | iNaturalist API token |
| `--recordings-dir DIR` | `<site>/` | Directory with source WAV files |
| `--attach-audio` | off | Attach the best-confidence detection as a WAV clip |
| `--dry-run` | off | Preview what would be uploaded without making API calls |

#### `locations.json`

Optional file in the project root mapping site names to coordinates and a human-readable place name:

```json
{
    "samsgully": {"lat": -43.627, "lon": 172.726, "name": "Sam's Gully"},
    "ranui":     {"lat": -43.627, "lon": 172.726, "name": "Ranui"}
}
```

This file is excluded from version control (`.gitignore`) as it may contain precise home coordinates.

### `species_list.py` — print expected species

Prints the BirdNET species list expected for the Christchurch, NZ location and season (hardcoded to September). No arguments.

```
python species_list.py
```

## Tests

The test suite uses [pytest](https://docs.pytest.org/) and covers `birdnet_model.py`, `paths.py`, `proc_recordings.py`, `query_detections.py`, and `plot_detections.py`.

Install pytest if needed:

```
pip install pytest
```

**Fast unit tests** (no BirdNET model load, ~1 second):

```
pytest -m "not integration"
```

**End-to-end integration tests** — run `proc_recordings.py` against the recordings in `test_recordings/` using the real BirdNET model (~1–5 minutes):

```
pytest tests/test_integration.py -v
```

**Full suite:**

```
pytest
```

The integration tests are tagged `@pytest.mark.integration` and are deselected by default when using `-m "not integration"`. They verify that all 17 test recordings are processed, events and dates are parsed correctly, detections have valid confidence scores, and re-running is idempotent (no duplicate rows).

## WAV Filename Format

Two formats are supported:

- **Old (5 components):** `YYYY_MM_DD_HH_MM.WAV` — event defaults to `Sunrise`
- **New (6 components):** `<EVENT>_YYYY_MM_DD_HH_MM.WAV` — event codes: `SR`=Sunrise, `SS`=Sunset, `DA`=Day

## Database Schema

Single table `detection`:

| Column | Type | Notes |
|--------|------|-------|
| `file_name` | TEXT | Basename of the source WAV |
| `event` | TEXT | `Sunrise`, `Sunset`, or `Day` |
| `date` | TEXT | ISO datetime parsed from filename |
| `common_name` | TEXT | BirdNET common name; `DUMMY` for sentinel rows |
| `scientific_name` | TEXT | BirdNET scientific name; `DUMMY` for sentinel rows |
| `start_time` | REAL | Seconds within the recording |
| `end_time` | REAL | Seconds within the recording |
| `confidence` | REAL | BirdNET confidence 0–1; 0.0 for sentinel rows |

Sentinel `DUMMY` rows mark files that were processed but yielded no detections, preventing re-analysis on subsequent runs. Exclude them in queries: `WHERE confidence > 0 AND common_name != 'DUMMY'`.

## Data Layout

Multiple recording sessions are kept as separate directories, each with its own `.db`:

```
hackthorne/   →  hackthorne_v3.db
ranui/        →  ranui_v3.db
samsgully/    →  samsgully_v3.db
```

Databases without the `_v3` suffix hold detections made with BirdNET V2.4 (via `birdnetlib`). They still work with all the query, plot and upload scripts, which find the same `<site>/` recordings for both. Don't combine or compare counts between the two: V3.0 detects far more birds in the same recordings, and its confidence scores are on a different scale. To get V3.0 results for older recordings, run `proc_recordings.py` on the directory again; the V2.4 database is left as it is.

V3.0 renamed some species. The names already used in the V2.4 databases and `bird_photos/` are kept (see `COMMON_NAMES` in `birdnet_model.py`). New Zealand Pigeon is stored as Kererū; searches ignore macrons, so `kereru` finds it.

Local bird photos (PNG, named `<Common_Name_With_Underscores>.png`) live in `bird_photos/` and are used by `plot_detections.py` when plotting a single species.

---

D. Q. McDonald — June 2026
