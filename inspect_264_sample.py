#!/usr/bin/env python3
"""
Sample .264 files and print metadata (resolution, fps, codec, pixel format, file size)
needed for MP4 conversion. Does NOT perform any conversion. Requires ffprobe.
"""

import json
import random
import shutil
import subprocess
import sys
from pathlib import Path


def find_264_files(directory: Path) -> list[Path]:
    files = sorted(directory.glob("*.264"))
    return [f.resolve() for f in files]


def sample_files_random(files: list[Path], count: int) -> list[Path]:
    """Pick `count` files at random (without replacement)."""
    if not files:
        return []
    if len(files) <= count:
        return list(files)
    return random.sample(files, count)


def parse_fps(r_frame_rate: str, avg_frame_rate: str) -> str:
    # Prefer avg_frame_rate; r_frame_rate on raw .264 is often the timebase, not real fps
    for rate in (avg_frame_rate, r_frame_rate):
        if not rate or rate == "0/0":
            continue
        try:
            num, den = map(int, rate.split("/"))
            if den:
                fps = num / den
                if fps > 240:
                    continue  # clearly a timebase artifact, not a real frame rate
                return f"{fps:.2f}" if fps != int(fps) else str(int(fps))
        except (ValueError, ZeroDivisionError):
            continue
    return "unknown (not in bitstream)"


def probe_file(path: Path) -> dict | None:
    result = subprocess.run(
        [
            "ffprobe",
            "-f", "h264",
            "-show_streams",
            "-v", "quiet",
            "-of", "json",
            str(path),
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode != 0:
        return None
    data = json.loads(result.stdout)
    streams = data.get("streams") or []
    return next((s for s in streams if s.get("codec_type") == "video"), None)


def format_size(nbytes: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if nbytes < 1024:
            return f"{nbytes:.1f} {unit}"
        nbytes /= 1024
    return f"{nbytes:.1f} TB"


def print_file_details(path: Path, info: dict | None) -> None:
    size = path.stat().st_size
    print(f"  File:         {path.name}")
    print(f"  Path:         {path}")
    print(f"  File size:    {format_size(size)}")

    if info is None:
        print("  Resolution:   (could not detect)")
        print("  Frame rate:   unknown")
        print("  Codec:        h264 (assumed)")
        print("  Pixel format: unknown")
        print("  Profile:      unknown")
        print(f"  Suggested:    ffmpeg -f h264 -r <fps> -i '{path.name}' -c copy '{path.stem}.mp4'")
        return

    w = info.get("width", "?")
    h = info.get("height", "?")
    print(f"  Resolution:   {w} x {h}")

    fps = parse_fps(info.get("r_frame_rate", ""), info.get("avg_frame_rate", ""))
    print(f"  Frame rate:   {fps}")

    print(f"  Codec:        {info.get('codec_name', 'h264')}")
    print(f"  Pixel format: {info.get('pix_fmt', 'unknown')}")
    print(f"  Profile:      {info.get('profile', 'unknown')}")
    print(f"  Level:        {info.get('level', 'unknown')}")

    if fps not in ("unknown (not in bitstream)", "unknown"):
        print(f"  Suggested:    ffmpeg -f h264 -r {fps} -i '{path.name}' -c copy '{path.stem}.mp4'")
    else:
        print(f"  Suggested:    ffmpeg -f h264 -r <fps> -i '{path.name}' -c copy '{path.stem}.mp4'")
        print("                (set -r manually, e.g. 15, 25, or 30)")


def get_signature(path: Path, info: dict | None) -> dict:
    """Return comparable dict: resolution, fps, codec, pix_fmt, profile, level."""
    if info is None:
        return {"resolution": None, "fps": None, "codec": None, "pix_fmt": None, "profile": None, "level": None}
    w = info.get("width")
    h = info.get("height")
    res = f"{w}x{h}" if (w and h) else None
    fps = parse_fps(info.get("r_frame_rate", ""), info.get("avg_frame_rate", ""))
    if fps in ("unknown (not in bitstream)", "unknown"):
        fps = None
    return {
        "resolution": res,
        "fps": fps,
        "codec": info.get("codec_name"),
        "pix_fmt": info.get("pix_fmt"),
        "profile": info.get("profile"),
        "level": info.get("level"),
    }


def check_inconsistencies(results: list[tuple[Path, dict | None]]) -> list[str]:
    """Compare signatures across results. Return list of inconsistency messages."""
    sigs = [get_signature(p, info) for p, info in results]
    messages = []
    keys = ["resolution", "fps", "codec", "pix_fmt", "profile", "level"]
    for key in keys:
        values = {s.get(key) for s in sigs}
        if len(values) > 1:
            by_val: dict[object, list[str]] = {}
            for (path, info), sig in zip(results, sigs):
                v = sig.get(key)
                by_val.setdefault(v, []).append(path.name)
            messages.append(f"  **{key}**: differs across files: {by_val}")
    return messages


def main() -> None:
    if not shutil.which("ffprobe"):
        print("Error: ffprobe not found. Install ffmpeg first (brew install ffmpeg).", file=sys.stderr)
        sys.exit(1)

    directory = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    sample_count = 20
    if len(sys.argv) > 2:
        try:
            sample_count = int(sys.argv[2])
        except ValueError:
            pass

    if not directory.is_dir():
        print(f"Error: not a directory: {directory}", file=sys.stderr)
        sys.exit(1)

    files = find_264_files(directory)
    if not files:
        print(f"No .264 files found in {directory}", file=sys.stderr)
        sys.exit(1)

    sampled = sample_files_random(files, min(sample_count, len(files)))
    results: list[tuple[Path, dict | None]] = []

    print(f"Sampled {len(sampled)} of {len(files)} .264 files (random) in {directory}\n")

    for path in sampled:
        print("=" * 60)
        try:
            info = probe_file(path)
        except Exception as e:
            print(f"  Error probing {path.name}: {e}")
            info = None
        results.append((path, info))
        print_file_details(path, info)

    print("=" * 60)
    inconsistencies = check_inconsistencies(results)
    if inconsistencies:
        print("\n*** INCONSISTENCIES DETECTED ***")
        for msg in inconsistencies:
            print(msg)
    else:
        print("\nNo inconsistencies: all sampled files have the same resolution, fps, codec, pixel format, profile, and level.")
    print(f"\nDone. {len(sampled)} files sampled, no conversions performed.")


if __name__ == "__main__":
    main()
