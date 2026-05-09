"""
Seedance Video Agent
====================
Generates a Minecraft/mining tutorial video using:
  1. Claude claude-opus-4-7  — writes the script + scene prompts
  2. Seedance 2.0  — renders each scene as a short MP4 clip
  3. ffmpeg  — concatenates clips into the final video

Backends supported:
  - fal.ai      (set FAL_KEY in .env)
  - BytePlus Ark (set BYTEPLUS_ARK_API_KEY in .env)

Usage:
    python main.py --topic "how to mine diamonds efficiently"
    python main.py --topic "building a nether portal" --resolution 1080p
    python main.py --topic "surviving your first night" --duration 6 --output my_video.mp4
    python main.py --topic "finding ancient debris" --dry-run
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

from script_agent import generate_script
from video_client import generate_clip
from composer import compose_video

load_dotenv()

BANNER = """
══════════════════════════════════════════════════════════════
  SEEDANCE VIDEO AGENT
══════════════════════════════════════════════════════════════
  Topic      : {topic}
  Duration   : {duration}s per clip
  Resolution : {resolution}
  Output     : {output}
══════════════════════════════════════════════════════════════
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a Minecraft tutorial video with Claude + Seedance 2.0.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--topic",
        default="how to mine diamonds efficiently in Minecraft",
        help="Tutorial topic (default: diamond mining).",
    )
    parser.add_argument(
        "--duration",
        type=int,
        default=8,
        help="Clip duration in seconds (default: 8).",
    )
    parser.add_argument(
        "--resolution",
        choices=["720p", "1080p"],
        default="720p",
        help="Video resolution (default: 720p).",
    )
    parser.add_argument(
        "--output",
        default="tutorial.mp4",
        help="Output video file (default: tutorial.mp4).",
    )
    parser.add_argument(
        "--clips-dir",
        default="clips",
        help="Directory to store intermediate clips (default: clips/).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Generate the script only; don't render video.",
    )
    parser.add_argument(
        "--script-file",
        metavar="PATH",
        help="Load an existing script JSON instead of generating a new one.",
    )
    return parser.parse_args()


def check_ffmpeg() -> None:
    import shutil
    if not shutil.which("ffmpeg"):
        print("ERROR: ffmpeg not found. Install it first:")
        print("  macOS: brew install ffmpeg")
        print("  Ubuntu: sudo apt install ffmpeg")
        sys.exit(1)


def main() -> None:
    args = parse_args()
    check_ffmpeg()

    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    if not anthropic_key:
        print("ERROR: ANTHROPIC_API_KEY not set. Copy .env.example → .env and add your key.")
        sys.exit(1)

    print(BANNER.format(
        topic=args.topic,
        duration=args.duration,
        resolution=args.resolution,
        output=args.output,
    ))

    # ── Step 1: Script ──────────────────────────────────────────────────────
    if args.script_file:
        print("[1/3] Loading script from file…")
        with open(args.script_file) as f:
            script = json.load(f)
    else:
        print("[1/3] Generating script with Claude claude-opus-4-7…")
        t0 = time.time()
        script = generate_script(args.topic, anthropic_key)
        print(f"  Done in {time.time() - t0:.1f}s — {len(script['scenes'])} scenes")

    # Save script alongside output
    script_path = Path(args.output).with_suffix(".json")
    script_path.write_text(json.dumps(script, indent=2))
    print(f"  Script saved → {script_path}")

    print(f"\n  Title: {script['title']}")
    print(f"  Desc : {script['description']}\n")
    for scene in script["scenes"]:
        print(f"  Scene {scene['id']:2d}: {scene['narration'][:70]}…" if len(scene['narration']) > 70 else f"  Scene {scene['id']:2d}: {scene['narration']}")

    if args.dry_run:
        print("\n[dry-run] Skipping video generation.")
        return

    # ── Step 2: Render clips ────────────────────────────────────────────────
    print(f"\n[2/3] Rendering {len(script['scenes'])} clips with Seedance 2.0…")
    clip_urls: list[str] = []
    for scene in script["scenes"]:
        sid = scene["id"]
        prompt = scene["visual_prompt"]
        print(f"  Scene {sid}: {prompt[:70]}…" if len(prompt) > 70 else f"  Scene {sid}: {prompt}")
        t0 = time.time()
        url = generate_clip(
            prompt,
            duration=args.duration,
            resolution=args.resolution,
        )
        print(f"    → {url[:80]}… ({time.time() - t0:.1f}s)")
        clip_urls.append(url)

    # ── Step 3: Compose ─────────────────────────────────────────────────────
    print(f"\n[3/3] Composing final video…")
    output = compose_video(
        clip_urls,
        output_path=args.output,
        work_dir=args.clips_dir,
    )

    total_dur = len(script["scenes"]) * args.duration
    size_mb = output.stat().st_size / 1_048_576

    print(f"\n{'═' * 64}")
    print(f"  Done!  {output}  ({total_dur}s, {size_mb:.1f} MB)")
    print(f"{'═' * 64}")


if __name__ == "__main__":
    main()
