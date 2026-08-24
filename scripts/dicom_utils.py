"""Shared helpers for reading gzip-compressed DICOM slices."""
import gzip
from pathlib import Path

import numpy as np
import pydicom


def read_dicom_gz(path: Path, stop_before_pixels: bool = False) -> pydicom.Dataset:
    """Decompress a .dcm.gz file in memory and parse it with pydicom."""
    with gzip.open(path, "rb") as f:
        raw = f.read()
    return pydicom.dcmread(pydicom.filebase.DicomBytesIO(raw), stop_before_pixels=stop_before_pixels)


def _slice_sort_key(ds: pydicom.Dataset):
    if hasattr(ds, "ImagePositionPatient"):
        return float(ds.ImagePositionPatient[2])
    if hasattr(ds, "SliceLocation"):
        return float(ds.SliceLocation)
    return int(getattr(ds, "InstanceNumber", 0))


def resolve_data_dir(data_dir, data_root: Path) -> Path:
    """Allow passing either a full path or just a folder name under data_root."""
    path = Path(data_dir)
    if path.is_dir():
        return path
    candidate = data_root / data_dir
    if candidate.is_dir():
        return candidate
    raise FileNotFoundError(f"No such series folder: {data_dir!r} (looked in '.' and {data_root})")


def sorted_series_paths(directory: Path):
    """List *.dcm.gz files in a directory in anatomical order (by slice position).

    Naming schemes vary a lot between series (plain numbers, UID-based names,
    zero-padded ids), so filenames are never trusted for ordering -- only the
    DICOM position/instance metadata is.

    Some folders (e.g. radiotherapy exports) mix the actual cross-sectional
    image series with unrelated non-image objects (RTSTRUCT/RTPLAN/RTRECORD,
    which carry no Rows/Columns) and small auxiliary image series (RTIMAGE
    portal images). Non-image objects are dropped, and if more than one
    distinct image series remains, the largest one (the real volumetric
    series) is kept and the rest are skipped, with a note printed either way.
    """
    paths = sorted(Path(directory).glob("*.dcm.gz"))
    if not paths:
        raise FileNotFoundError(f"No .dcm.gz files found in {directory}")

    headers = [(p, read_dicom_gz(p, stop_before_pixels=True)) for p in paths]

    image_headers = [(p, ds) for p, ds in headers if hasattr(ds, "Rows") and hasattr(ds, "Columns")]
    skipped_non_image = len(headers) - len(image_headers)
    if not image_headers:
        raise ValueError(f"No image slices found in {directory} (all {len(headers)} objects lack Rows/Columns)")
    if skipped_non_image:
        print(f"  (skipping {skipped_non_image} non-image object(s) in {directory.name}, e.g. RTSTRUCT/RTPLAN/RTRECORD)")

    by_series = {}
    for p, ds in image_headers:
        key = str(ds.get("SeriesInstanceUID", "unknown"))
        by_series.setdefault(key, []).append((p, ds))

    if len(by_series) > 1:
        chosen_key = max(by_series, key=lambda k: len(by_series[k]))
        skipped_other_series = sum(len(v) for k, v in by_series.items() if k != chosen_key)
        print(
            f"  (multiple image series in {directory.name}; using the largest "
            f"({len(by_series[chosen_key])} slices), skipping {skipped_other_series} from {len(by_series) - 1} other series)"
        )
        image_headers = by_series[chosen_key]

    image_headers.sort(key=lambda pair: _slice_sort_key(pair[1]))
    return [p for p, _ in image_headers]


def load_series(directory: Path):
    """Load all *.dcm.gz files in a directory, sorted into anatomical order.

    Returns (datasets, pixel_volume) where pixel_volume is a float32 array
    of shape (num_slices, rows, cols) with rescale slope/intercept applied,
    ordered by ImagePositionPatient (z) when available, else InstanceNumber.
    """
    paths = sorted_series_paths(directory)
    datasets = [read_dicom_gz(p) for p in paths]

    slices = []
    for ds in datasets:
        arr = ds.pixel_array.astype(np.float32)
        slope = float(getattr(ds, "RescaleSlope", 1))
        intercept = float(getattr(ds, "RescaleIntercept", 0))
        arr = arr * slope + intercept
        slices.append(arr)

    volume = np.stack(slices, axis=0)
    return datasets, volume
