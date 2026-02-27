# Cam footage .264 → MP4 converter

Converts raw H.264 (`.264`) camera clips to MP4 and saves them in an `mp4` subfolder. Output filenames use the time range from the source (e.g. `P260130_000000_001006.264` → `001 - 12.00.00 AM - 12.10.06 AM.mp4`) so they sort in chronological order. Conversion is stream copy only (no re-encode).

**Requirements:** Python 3, [ffmpeg](https://ffmpeg.org/) on your PATH.

## How to run

From the folder that contains your `.264` files:

```bash
python3 convert_all_264_to_mp4.py
```

Or pass a directory explicitly:

```bash
python3 convert_all_264_to_mp4.py /path/to/folder/with/264/files
```

MP4s are written to `mp4/` inside that directory (created if missing).
