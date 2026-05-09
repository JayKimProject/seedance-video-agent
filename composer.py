"""
Composer — downloads individual video clips and concatenates them with ffmpeg.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
import urllib.request
from pathlib import Path


def download_clip(url: str, dest: Path, verbose: bool = True) -> Path:
    if verbose:
        print(f"  [download] {url[:80]}…")
    urllib.request.urlretrieve(url, dest)
    return dest


def concat_clips(clip_paths: list[Path], output: Path, verbose: bool = True) -> Path:
    """Concatenate MP4 clips using ffmpeg concat demuxer."""
    if len(clip_paths) == 1:
        import shutil
        shutil.copy(clip_paths[0], output)
        return output

    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        list_file = f.name
        for p in clip_paths:
            f.write(f"file '{p.resolve()}'\n")

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", list_file,
        "-c", "copy",
        str(output),
    ]

    if verbose:
        print(f"  [ffmpeg] concatenating {len(clip_paths)} clips → {output.name}")

    result = subprocess.run(cmd, capture_output=True, text=True)
    os.unlink(list_file)

    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg failed:\n{result.stderr[-800:]}")

    return output


def compose_video(
    clip_urls: list[str],
    output_path: str | Path = "output.mp4",
    work_dir: str | Path | None = None,
    verbose: bool = True,
) -> Path:
    """
    Download *clip_urls* in order and concatenate into *output_path*.
    Returns the Path to the final video.
    """
    output = Path(output_path)
    wd = Path(work_dir) if work_dir else output.parent / "clips"
    wd.mkdir(parents=True, exist_ok=True)

    clip_paths: list[Path] = []
    for i, url in enumerate(clip_urls):
        dest = wd / f"clip_{i:03d}.mp4"
        download_clip(url, dest, verbose=verbose)
        clip_paths.append(dest)

    return concat_clips(clip_paths, output, verbose=verbose)
