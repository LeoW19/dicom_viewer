"""Run slice extraction + 3D reconstruction for every series folder under data/.

Discovers every subfolder of data/ that contains at least one *.dcm.gz file
and processes it independently, so newly copied folders are picked up
automatically -- nothing needs to be hardcoded per series.

Usage:
    python process_all.py
"""
from pathlib import Path

from extract_slice import extract_slice
from reconstruct_3d import reconstruct

ROOT = Path(__file__).resolve().parent.parent
DATA_ROOT = ROOT / "data"


def main():
    series_dirs = sorted(
        p for p in DATA_ROOT.iterdir() if p.is_dir() and any(p.glob("*.dcm.gz"))
    )
    if not series_dirs:
        print(f"No series with *.dcm.gz files found under {DATA_ROOT}")
        return

    print(f"Found {len(series_dirs)} series: {', '.join(d.name for d in series_dirs)}\n")

    for data_dir in series_dirs:
        print(f"=== {data_dir.name} ===")
        try:
            extract_slice(data_dir)
            reconstruct(data_dir)
        except Exception as exc:
            print(f"  FAILED: {exc}")
        print()


if __name__ == "__main__":
    main()
