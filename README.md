# Seedance Video Agent

Generate Minecraft / mining tutorial videos end-to-end with:

1. **Claude claude-opus-4-7** — writes the script and cinematic scene prompts
2. **Seedance 2.0** — renders each scene as a short MP4 clip (ByteDance's SoTA text-to-video model)
3. **ffmpeg** — concatenates clips into the final video

## Architecture

```
User Topic
    │
    ▼
ScriptAgent  (claude-opus-4-7 + adaptive thinking)
    │  generates: title, narration, visual_prompt × N scenes
    ▼
VideoClient  (Seedance 2.0)
    │  fal.ai  or  BytePlus Ark backend
    │  renders each visual_prompt → MP4 URL
    ▼
Composer  (ffmpeg)
    │  downloads clips → concat demuxer
    ▼
tutorial.mp4
```

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
cp .env.example .env
```

Add your keys to `.env`:

```
ANTHROPIC_API_KEY=sk-ant-...
FAL_KEY=...          # get one at fal.ai (preferred)
```

### 2. Install ffmpeg

```bash
# macOS
brew install ffmpeg

# Ubuntu / Debian
sudo apt install ffmpeg
```

### 3. Get a Seedance API key

**fal.ai** (easiest, no waitlist):
- Sign up at [fal.ai](https://fal.ai)
- Go to Settings → API Keys → New Key
- Set `FAL_KEY` in your `.env`

**BytePlus Ark** (native ByteDance endpoint):
- Apply at [console.volcengine.com](https://console.volcengine.com)
- Set `BYTEPLUS_ARK_API_KEY` in your `.env`

## Usage

```bash
# Default: diamond mining tutorial
python main.py

# Custom topic
python main.py --topic "how to build a nether portal"

# Higher resolution
python main.py --topic "surviving your first night" --resolution 1080p

# Shorter clips, custom output file
python main.py --topic "finding ancient debris" --duration 6 --output ancient_debris.mp4

# Dry run — generate script only, no video rendering
python main.py --topic "crafting a diamond pickaxe" --dry-run

# Use an existing script file
python main.py --script-file tutorial.json --output rerender.mp4
```

## Sample Output

```
══════════════════════════════════════════════════════════════
  SEEDANCE VIDEO AGENT
══════════════════════════════════════════════════════════════
  Topic      : how to mine diamonds efficiently in Minecraft
  Duration   : 8s per clip
  Resolution : 720p
  Output     : tutorial.mp4
══════════════════════════════════════════════════════════════

[1/3] Generating script with Claude claude-opus-4-7…
  Done in 4.2s — 6 scenes
  Script saved → tutorial.json

  Title: Diamond Mining Guide for Beginners
  Desc : Learn the most efficient strategies to find and mine diamonds in Minecraft.

  Scene  1: Open your Minecraft world and dig straight down to level Y=-58…
  Scene  2: Mine in a strip pattern, spacing tunnels 2 blocks apart…
  ...

[2/3] Rendering 6 clips with Seedance 2.0…
  [seedance] using fal.ai backend
  Scene 1: A Minecraft player descends a staircase mineshaft into deep slate…
    → https://fal.ai/files/abc123.mp4 (18.3s)
  ...

[3/3] Composing final video…
  [ffmpeg] concatenating 6 clips → tutorial.mp4

════════════════════════════════════════════════════════════════
  Done!  tutorial.mp4  (48s, 42.7 MB)
════════════════════════════════════════════════════════════════
```

## Project Structure

```
seedance-video-agent/
├── main.py           # CLI entry point (argparse + orchestration)
├── script_agent.py   # Claude generates script + scene prompts
├── video_client.py   # Seedance 2.0 client (fal.ai + BytePlus Ark)
├── composer.py       # Download clips + ffmpeg concat
├── requirements.txt
├── .env.example
└── README.md
```

## Seedance 2.0 Model Card

Seedance 2.0 (ByteDance) is a unified video generation architecture that achieves SoTA on:
- EvalCrafter: 83.37 / 80.70
- VBench: 82.60 / 82.53
- VideoScore: 3.73

The model supports text-to-video and image-to-video, 5–8 second clips, 720p/1080p, with audio generation.

## API Features Used

| Feature | Where |
|---|---|
| `claude-opus-4-7` | Script generation |
| Adaptive thinking | Scene prompt crafting |
| `bytedance/seedance-2.0/text-to-video` | Video clip rendering |
| fal.ai `fal_client.subscribe` | Sync generate + poll |
| BytePlus Ark async tasks | Alternative backend |
| ffmpeg concat demuxer | Video composition |

## Requirements

- Python 3.10+
- `anthropic >= 0.40.0`
- `fal-client >= 0.5.0`
- `requests >= 2.31.0`
- `python-dotenv >= 1.0.0`
- `ffmpeg` binary in PATH
