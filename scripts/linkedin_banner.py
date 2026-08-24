"""Generate a LinkedIn profile banner from a CT slice.

Single job: turn one DICOM slice (by default, slice 201 of the WholeBody
series) into a full-bleed 1584x396 image with no white edges and no text.

Usage:
    python linkedin_banner.py
    python linkedin_banner.py --index 150 --cmap gray --out output/banner.png
"""
import argparse
from pathlib import Path

import numpy as np
from matplotlib import colormaps
from PIL import Image

from dicom_utils import read_dicom_gz, resolve_data_dir, sorted_series_paths

ROOT = Path(__file__).resolve().parent.parent
DATA_ROOT = ROOT / "data"

BANNER_WIDTH = 1584
BANNER_HEIGHT = 396


def make_banner(
    data_dir="WholeBody",
    index=201,
    out=None,
    cmap_name="bone",
    window_center=40.0,
    window_width=400.0,
    side_crop=0.06,
    vertical_anchor=2 / 3,
):
    data_dir = resolve_data_dir(data_dir, DATA_ROOT)
    paths = sorted_series_paths(data_dir)
    index = max(0, min(index, len(paths) - 1))
    path = paths[index]
    ds = read_dicom_gz(path)

    arr = ds.pixel_array.astype(np.float32)
    slope = float(ds.get("RescaleSlope", 1))
    intercept = float(ds.get("RescaleIntercept", 0))
    arr = arr * slope + intercept

    vmin = window_center - window_width / 2
    vmax = window_center + window_width / 2
    arr = np.clip(arr, vmin, vmax)
    arr = (arr - vmin) / (vmax - vmin)  # -> 0..1

    # Trim a margin off each side first: the circular CT scan field leaves black
    # crescents near the left/right edges of a wide crop, which look distracting
    # as a banner background.
    h, w = arr.shape
    if side_crop:
        margin = int(round(w * side_crop))
        arr = arr[:, margin : w - margin]

    # Crop to the banner's 4:1 aspect ratio (no letterboxing / white edges), positioned
    # vertically by vertical_anchor (0=top, 0.5=center, 1=bottom -- e.g. 2/3 favors the
    # lower third of the slice, where the spine sits), then upscale to the target size.
    h, w = arr.shape
    target_ratio = BANNER_WIDTH / BANNER_HEIGHT
    crop_h = int(round(w / target_ratio))
    if crop_h <= h:
        top = int(round(vertical_anchor * h - crop_h / 2))
        top = max(0, min(top, h - crop_h))
        arr = arr[top : top + crop_h, :]
    else:
        crop_w = int(round(h * target_ratio))
        left = (w - crop_w) // 2
        arr = arr[:, left : left + crop_w]

    rgb = (colormaps[cmap_name](arr)[:, :, :3] * 255).astype(np.uint8)
    img = Image.fromarray(rgb, mode="RGB").resize((BANNER_WIDTH, BANNER_HEIGHT), Image.LANCZOS)

    out_path = Path(out) if out else ROOT / "output" / "linkedin_banner.png"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    print(f"Slice {index}/{len(paths) - 1} from {data_dir.name} -> {out_path} ({img.size[0]}x{img.size[1]})")
    return out_path


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-dir", default="WholeBody", help="Series folder name under data/ (default: WholeBody)")
    parser.add_argument("--index", type=int, default=201, help="0-based slice index (default: 201)")
    parser.add_argument("--out", default=None, help="Output path (default: output/linkedin_banner.png)")
    parser.add_argument("--cmap", default="bone", help="Matplotlib colormap name, e.g. gray, bone (default: bone)")
    parser.add_argument("--window-center", type=float, default=40.0, help="HU window center (default: 40, soft tissue)")
    parser.add_argument("--window-width", type=float, default=400.0, help="HU window width (default: 400, soft tissue)")
    parser.add_argument("--side-crop", type=float, default=0.06, help="Fraction trimmed off each side before cropping to the banner ratio (default: 0.06)")
    parser.add_argument("--vertical-anchor", type=float, default=2 / 3, help="Vertical crop position: 0=top, 0.5=center, 1=bottom (default: 0.667, lower third -> spine visible)")
    args = parser.parse_args()

    make_banner(
        data_dir=args.data_dir,
        index=args.index,
        out=args.out,
        cmap_name=args.cmap,
        window_center=args.window_center,
        window_width=args.window_width,
        side_crop=args.side_crop,
        vertical_anchor=args.vertical_anchor,
    )


if __name__ == "__main__":
    main()
