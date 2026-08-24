"""Extract a single preview slice (PNG) from any gzip-compressed DICOM series.

Works on any folder under data/ regardless of its filename scheme (plain
numbers, UID-based names, zero-padded ids, ...) since slices are ordered by
DICOM position metadata, not by filename.

Examples:
    python extract_slice.py Crane
    python extract_slice.py Crane --index 5
    python extract_slice.py data/MammaCa --out output/mamma_mid.png
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from dicom_utils import read_dicom_gz, resolve_data_dir, sorted_series_paths

ROOT = Path(__file__).resolve().parent.parent
DATA_ROOT = ROOT / "data"


def extract_slice(data_dir, index: int | None = None, out: str | None = None) -> Path:
    data_dir = resolve_data_dir(data_dir, DATA_ROOT)
    paths = sorted_series_paths(data_dir)

    if index is None:
        index = len(paths) // 2
    if not (0 <= index < len(paths)):
        raise IndexError(f"index {index} out of range for {len(paths)} slices in {data_dir}")

    path = paths[index]
    ds = read_dicom_gz(path)

    print(f"Series: {data_dir.name}  ({len(paths)} slices)")
    print(f"Selected index {index}/{len(paths) - 1}: {path.name}")
    print(f"  Modality: {ds.get('Modality')}")
    print(f"  Rows x Cols: {ds.Rows} x {ds.Columns}")
    print(f"  PixelSpacing: {ds.get('PixelSpacing')}")
    print(f"  SliceThickness: {ds.get('SliceThickness')}")
    print(f"  WindowCenter/Width: {ds.get('WindowCenter')} / {ds.get('WindowWidth')}")

    arr = ds.pixel_array.astype(float)
    slope = float(ds.get("RescaleSlope", 1))
    intercept = float(ds.get("RescaleIntercept", 0))
    arr = arr * slope + intercept

    wc = ds.get("WindowCenter")
    ww = ds.get("WindowWidth")
    if wc is not None and ww is not None:
        wc = float(wc[0] if hasattr(wc, "__iter__") else wc)
        ww = float(ww[0] if hasattr(ww, "__iter__") else ww)
        vmin, vmax = wc - ww / 2, wc + ww / 2
    else:
        vmin, vmax = arr.min(), arr.max()

    out_path = Path(out) if out else ROOT / "output" / data_dir.name / f"slice_{index}.png"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    plt.figure(figsize=(6, 6))
    plt.imshow(arr, cmap="gray", vmin=vmin, vmax=vmax)
    plt.axis("off")
    plt.title(f"{data_dir.name} slice {index}")
    plt.savefig(out_path, dpi=150, bbox_inches="tight", pad_inches=0.1)
    plt.close()
    print(f"Saved {out_path}")
    return out_path


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "data_dir",
        nargs="?",
        help="Series folder: a name under data/ (e.g. Crane) or a full/relative path.",
    )
    parser.add_argument("--index", type=int, default=None, help="0-based position in the sorted series (default: middle slice)")
    parser.add_argument("--out", default=None, help="Output PNG path (default: output/<series-name>/slice_<index>.png)")
    args = parser.parse_args()

    if not args.data_dir:
        available = sorted(p.name for p in DATA_ROOT.iterdir() if p.is_dir())
        parser.error(f"data_dir is required. Available under {DATA_ROOT}: {', '.join(available)}")

    extract_slice(args.data_dir, index=args.index, out=args.out)


if __name__ == "__main__":
    main()
