#!/usr/bin/env python3
"""
Convert all .264 files in the directory to MP4 and save in an 'mp4' subfolder.
Uses: -f h264 -r 25 -c copy (no re-encode).
"""

import subprocess
import sys
from pathlib import Path


def find_264_files(directory: Path) -> list[Path]:
    files = sorted(directory.glob("*.264"))
    return [f.resolve() for f in files]


def hhmmss_to_12h(hhmmss: str) -> str:
    """Convert HHMMSS (e.g. '014100') to 12-hour AM/PM string (e.g. '1:41:00 AM')."""
    if len(hhmmss) != 6 or not hhmmss.isdigit():
        return hhmmss
    h = int(hhmmss[0:2])
    m = int(hhmmss[2:4])
    s = int(hhmmss[4:6])
    if h == 0:
        return f"12:{m:02d}:{s:02d} AM"
    if h < 12:
        return f"{h}:{m:02d}:{s:02d} AM"
    if h == 12:
        return f"12:{m:02d}:{s:02d} PM"
    return f"{h - 12}:{m:02d}:{s:02d} PM"


def mp4_name_from_264_stem(stem: str) -> str:
    """
    From stem like 'P260130_000000_001006' extract start/end times and
    return MP4 filename in AM/PM format, e.g. '12.00.00 AM - 12.10.06 AM.mp4'.
    Uses dots instead of colons for filesystem compatibility.
    """
    parts = stem.split("_")
    if len(parts) < 3:
        return f"{stem}.mp4"
    start = parts[-2]  # e.g. 000000
    end = parts[-1]   # e.g. 001006
    start_12 = hhmmss_to_12h(start).replace(":", ".")
    end_12 = hhmmss_to_12h(end).replace(":", ".")
    return f"{start_12} - {end_12}.mp4"


def convert_to_mp4(path: Path, out_dir: Path, index: int, total: int) -> bool:
    """Convert one .264 file to MP4. Returns True on success.
    index is 1-based; used as zero-padded prefix so files sort chronologically.
    """
    base_name = mp4_name_from_264_stem(path.stem)
    pad_width = len(str(total))
    prefix = str(index).zfill(pad_width)
    out_name = f"{prefix} - {base_name}"
    out_path = out_dir / out_name
    try:
        result = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-f", "h264",
                "-r", "25",
                "-i", str(path),
                "-c", "copy",
                str(out_path),
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if result.returncode != 0:
            print(f"  Error: {result.stderr.strip()}", file=sys.stderr)
            return False
        print(f"  -> {out_path.name}")
        return True
    except subprocess.TimeoutExpired:
        print(f"  Error: ffmpeg timed out", file=sys.stderr)
        return False
    except FileNotFoundError:
        print("  Error: ffmpeg not found", file=sys.stderr)
        return False


def main() -> None:
    directory = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    out_dir = directory / "mp4"

    if not directory.is_dir():
        print(f"Error: not a directory: {directory}", file=sys.stderr)
        sys.exit(1)

    out_dir.mkdir(parents=True, exist_ok=True)

    files = find_264_files(directory)
    if not files:
        print(f"No .264 files found in {directory}", file=sys.stderr)
        sys.exit(1)

    print(f"Converting all {len(files)} .264 files to MP4")
    print(f"Output folder: {out_dir.resolve()}\n")
    print("Format: -f h264 -r 25 -c copy (no re-encode)")
    print("=" * 60)

    ok = 0
    for i, path in enumerate(files, 1):
        print(f"\n[{i}/{len(files)}] {path.name}")
        if convert_to_mp4(path, out_dir, index=i, total=len(files)):
            ok += 1

    print("=" * 60)
    print(f"\nDone. {ok}/{len(files)} converted successfully.")
    print(f"MP4s saved in: {out_dir}")


if __name__ == "__main__":
    main()
