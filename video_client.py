"""
Seedance 2.0 video client.

Supports two backends:
  - fal.ai  (FAL_KEY env var)          — easiest, no waitlist
  - BytePlus Ark  (BYTEPLUS_ARK_API_KEY) — native ByteDance endpoint

Auto-selects based on which API key is set. fal.ai takes priority.
"""

from __future__ import annotations

import os
import time
import requests


# ── fal.ai backend ──────────────────────────────────────────────────────────

FAL_MODEL = "bytedance/seedance-2.0/text-to-video"


def _fal_generate(prompt: str, duration: int = 8, resolution: str = "720p") -> str:
    """Submit + wait via fal.ai. Returns a video URL."""
    import fal_client  # type: ignore

    result = fal_client.subscribe(
        FAL_MODEL,
        arguments={
            "prompt": prompt,
            "duration": str(duration),
            "resolution": resolution,
            "aspect_ratio": "16:9",
            "generate_audio": False,
        },
    )
    # result.video.url or result["video"]["url"]
    if hasattr(result, "video"):
        return result.video.url
    return result["video"]["url"]


# ── BytePlus Ark backend ─────────────────────────────────────────────────────

ARK_BASE = "https://ark.ap-southeast.bytepluses.com/api/v3"
ARK_MODEL = "dreamina-seedance-2-0-260128"
POLL_INTERVAL = 8  # seconds


def _ark_submit(prompt: str, duration: int, resolution: str, api_key: str) -> str:
    """Submit an async generation task. Returns task_id."""
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    width, height = ("1280", "720") if resolution == "720p" else ("1920", "1080")
    payload = {
        "model": ARK_MODEL,
        "content": [{"type": "text", "text": prompt}],
        "parameters": {
            "duration": duration,
            "width": int(width),
            "height": int(height),
        },
    }
    resp = requests.post(f"{ARK_BASE}/contents/generations/tasks", json=payload, headers=headers, timeout=30)
    resp.raise_for_status()
    return resp.json()["id"]


def _ark_poll(task_id: str, api_key: str) -> str:
    """Poll until done. Returns video URL."""
    headers = {"Authorization": f"Bearer {api_key}"}
    url = f"{ARK_BASE}/contents/generations/tasks/{task_id}"
    while True:
        resp = requests.get(url, headers=headers, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        status = data.get("status", "")
        if status == "succeeded":
            return data["content"][0]["video"]["url"]
        if status in ("failed", "cancelled"):
            raise RuntimeError(f"Task {task_id} {status}: {data.get('error')}")
        time.sleep(POLL_INTERVAL)


def _ark_generate(prompt: str, duration: int, resolution: str, api_key: str) -> str:
    task_id = _ark_submit(prompt, duration, resolution, api_key)
    print(f"  [ark] task {task_id} submitted, polling…")
    return _ark_poll(task_id, api_key)


# ── Public interface ─────────────────────────────────────────────────────────

def generate_clip(
    prompt: str,
    duration: int = 8,
    resolution: str = "720p",
    *,
    fal_key: str | None = None,
    ark_key: str | None = None,
    verbose: bool = True,
) -> str:
    """
    Generate a video clip from *prompt* using Seedance 2.0.
    Returns a URL to the generated MP4.

    Prefers fal.ai when fal_key is set; falls back to BytePlus Ark.
    """
    fal_key = fal_key or os.getenv("FAL_KEY", "")
    ark_key = ark_key or os.getenv("BYTEPLUS_ARK_API_KEY", "")

    if not fal_key and not ark_key:
        raise EnvironmentError(
            "Set FAL_KEY (fal.ai) or BYTEPLUS_ARK_API_KEY in your .env file."
        )

    if fal_key:
        if verbose:
            print("  [seedance] using fal.ai backend")
        os.environ.setdefault("FAL_KEY", fal_key)
        return _fal_generate(prompt, duration, resolution)
    else:
        if verbose:
            print("  [seedance] using BytePlus Ark backend")
        return _ark_generate(prompt, duration, resolution, ark_key)
