# DICOM Viewer

Small collection of Python scripts to reconstruct images from gzip-compressed
DICOM series (CT scans stored as `*.dcm.gz` files) — extract individual
slices, build 3D volumes, and generate derived images like a LinkedIn banner.

## Setup

Requires Python 3.10+.

```
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Data layout

Place series folders under `data/`, one folder per series, each containing
`*.dcm.gz` files:

```
data/
  Crane/
  MammaCa/
  ProstataCa/
  WholeBody/
```

Filenames within a folder don't need to follow any convention (plain numbers,
UID-based names, zero-padded ids all work) — slices are ordered using DICOM
position metadata, not filenames. Folders that mix in non-image objects
(RTSTRUCT/RTPLAN/RTRECORD) or multiple image series (e.g. RTIMAGE portal
images) are handled automatically: non-image objects are dropped, and the
largest image series is used.

`data/` is gitignored — supply your own DICOM files locally.

## Scripts

All scripts live in `scripts/` and are run with the venv's Python. A series
can be referenced either by its folder name under `data/` (e.g. `Crane`) or
by a full/relative path.

### Extract a single slice

```
.venv\Scripts\python.exe scripts\extract_slice.py Crane
.venv\Scripts\python.exe scripts\extract_slice.py Crane --index 5
```

Saves a windowed PNG preview to `output/<series>/slice_<index>.png`. Defaults
to the middle slice of the series.

### Reconstruct a 3D volume

```
.venv\Scripts\python.exe scripts\reconstruct_3d.py Crane
```

Saves to `output/<series>/`:
- `volume.nii.gz` — NIfTI volume, viewable in 3D Slicer / ITK-SNAP / napari
- `volume.npy` — raw numpy array, shape `(slices, rows, cols)`
- `ortho_views.png` — axial / coronal / sagittal / max-intensity-projection preview

### Process every series at once

```
.venv\Scripts\python.exe scripts\process_all.py
```

Discovers every folder under `data/` containing `*.dcm.gz` files and runs
both slice extraction and 3D reconstruction for each — new folders dropped
into `data/` are picked up automatically, nothing to configure.

### Generate a LinkedIn banner

```
.venv\Scripts\python.exe scripts\linkedin_banner.py
```

Turns one CT slice (default: slice 201 of `WholeBody`) into a full-bleed
1584×396 banner image, no white edges, no text, cropped to the lower third
by default so the spine is visible. Saved to `output/linkedin_banner.png`.
Useful flags: `--index`, `--data-dir`, `--cmap` (e.g. `gray`, `bone`),
`--vertical-anchor` (0=top, 0.5=center, 1=bottom), `--side-crop`.

## Output

Everything under `output/` is generated and gitignored — safe to delete and
regenerate at any time via the scripts above.

## Shared code

`scripts/dicom_utils.py` holds the shared DICOM-reading logic (gzip
decompression, slice ordering/filtering, volume loading) used by every
script above — not a script to run directly.
