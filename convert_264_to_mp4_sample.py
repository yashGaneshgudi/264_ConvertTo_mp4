#!/usr/bin/env python3
"""
Convert a random sample of .264 files to MP4. Uses format detected from the footage:
- Format: raw H.264 (-f h264)
- Resolution: 1920 x 1080
- Frame rate: 25 fps
- Codec copy (no re-encode)
"""

import random
import subprocess
import sys
from pathlib import Path


def find_264_files(directory: Path) -> list[Path]:
    files = sorted(directory.glob("*.264"))
    return [f.resolve() for f in files]


def sample_files(files: list[Path], count: int) -> list[Path]:
    if not files:
        return []
    if len(files) <= count:
        return list(files)
    return random.sample(files, count)


def convert_to_mp4(path: Path, out_dir: Path | None = None) -> bool:
    """Convert one .264 file to MP4. Returns True on success."""
    out_dir = out_dir or path.parent
    out_path = out_dir / f"{path.stem}.mp4"
    try:
        result = subprocess.run(
            [
                "ffmpeg",
                "-y",  # overwrite output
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
        print(f"  -> {out_path}")
        return True
    except subprocess.TimeoutExpired:
        print(f"  Error: ffmpeg timed out", file=sys.stderr)
        return False
    except FileNotFoundError:
        print("  Error: ffmpeg not found", file=sys.stderr)
        return False


def main() -> None:
    directory = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    out_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else directory
    count = 5
    if len(sys.argv) > 3:
        try:
            count = int(sys.argv[3])
        except ValueError:
            pass

    if not directory.is_dir():
        print(f"Error: not a directory: {directory}", file=sys.stderr)
        sys.exit(1)
    if out_dir and not out_dir.is_dir():
        out_dir.mkdir(parents=True, exist_ok=True)

    files = find_264_files(directory)
    if not files:
        print(f"No .264 files found in {directory}", file=sys.stderr)
        sys.exit(1)

    sampled = sample_files(files, min(count, len(files)))
    print(f"Converting {len(sampled)} of {len(files)} .264 files to MP4")
    print(f"Output directory: {out_dir.resolve()}\n")
    print("Format: -f h264 -r 25 -c copy (no re-encode)")
    print("=" * 60)

    ok = 0
    for path in sampled:
        print(f"\n  {path.name}")
        if convert_to_mp4(path, out_dir):
            ok += 1

    print("=" * 60)
    print(f"\nDone. {ok}/{len(sampled)} converted successfully.")


if __name__ == "__main__":
    main()
