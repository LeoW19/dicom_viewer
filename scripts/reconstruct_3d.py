"""Reconstruct a 3D volume from all gzip-compressed DICOM slices in a series.

Works on any folder under data/ regardless of its filename scheme, since
slices are ordered by DICOM position metadata, not by filename.

For a series named <name>, saves into output/<name>/:
  - volume.nii.gz   (NIfTI volume, viewable in 3D Slicer / ITK-SNAP / napari)
  - volume.npy      (raw numpy array, shape (slices, rows, cols))
  - ortho_views.png (axial / coronal / sagittal / max-intensity-projection preview)

Examples:
    python reconstruct_3d.py Crane
    python reconstruct_3d.py data/WholeBody --out-dir output/wb
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import nibabel as nib
import numpy as np

from dicom_utils import load_series, resolve_data_dir

ROOT = Path(__file__).resolve().parent.parent
DATA_ROOT = ROOT / "data"


def reconstruct(data_dir, out_dir: str | None = None) -> Path:
    data_dir = resolve_data_dir(data_dir, DATA_ROOT)
    out_dir = Path(out_dir) if out_dir else ROOT / "output" / data_dir.name
    out_dir.mkdir(parents=True, exist_ok=True)

    datasets, volume = load_series(data_dir)
    print(f"Series: {data_dir.name}")
    print(f"Loaded {len(datasets)} slices -> volume shape {volume.shape} ({volume.dtype})")

    ds0 = datasets[0]
    px_spacing = [float(x) for x in ds0.get("PixelSpacing", [1.0, 1.0])]
    thickness = float(ds0.get("SliceThickness", 1.0))
    # (row_spacing, col_spacing, slice_thickness) -> reorder to (x, y, z) for the affine
    voxel_size = (px_spacing[1], px_spacing[0], thickness)

    affine = np.diag([voxel_size[0], voxel_size[1], voxel_size[2], 1.0])
    # nibabel expects array axes as (x, y, z); our volume is (z, y, x) -> transpose
    vol_xyz = np.transpose(volume, (2, 1, 0))

    nifti_path = out_dir / "volume.nii.gz"
    nib.save(nib.Nifti1Image(vol_xyz.astype(np.float32), affine), nifti_path)
    print(f"Saved {nifti_path}")

    npy_path = out_dir / "volume.npy"
    np.save(npy_path, volume)
    print(f"Saved {npy_path}")

    z, y, x = volume.shape
    axial = volume[z // 2, :, :]
    coronal = volume[:, y // 2, :]
    sagittal = volume[:, :, x // 2]
    mip = volume.max(axis=0)

    # Physical aspect ratio (mm per voxel) so slice-axis views aren't distorted.
    z_over_xy = voxel_size[2] / voxel_size[0]

    fig, axes = plt.subplots(1, 4, figsize=(16, 6))
    for ax, img, title, aspect in zip(
        axes,
        [axial, coronal, sagittal, mip],
        ["Axial (mid)", "Coronal (mid)", "Sagittal (mid)", "Max Intensity Projection"],
        [1.0, z_over_xy, z_over_xy, 1.0],
    ):
        ax.imshow(img, cmap="gray", aspect=aspect)
        ax.set_title(title)
        ax.axis("off")

    fig.suptitle(data_dir.name)
    fig.tight_layout()
    preview_path = out_dir / "ortho_views.png"
    fig.savefig(preview_path, dpi=150)
    plt.close(fig)
    print(f"Saved {preview_path}")
    return out_dir


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "data_dir",
        nargs="?",
        help="Series folder: a name under data/ (e.g. Crane) or a full/relative path.",
    )
    parser.add_argument("--out-dir", default=None, help="Output directory (default: output/<series-name>)")
    args = parser.parse_args()

    if not args.data_dir:
        available = sorted(p.name for p in DATA_ROOT.iterdir() if p.is_dir())
        parser.error(f"data_dir is required. Available under {DATA_ROOT}: {', '.join(available)}")

    reconstruct(args.data_dir, out_dir=args.out_dir)


if __name__ == "__main__":
    main()
