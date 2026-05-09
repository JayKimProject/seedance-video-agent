"""
Script Agent — uses Claude claude-opus-4-7 to generate a Minecraft/mining tutorial
broken into short scene prompts suitable for Seedance text-to-video.
"""

from __future__ import annotations

import json
import os
import anthropic

SYSTEM_PROMPT = """You are a video script writer specializing in Minecraft tutorial content.
Given a tutorial topic, produce a structured JSON script with:
- title: short video title
- description: 1-sentence video description
- scenes: list of 4-8 scenes, each with:
  - id: integer scene number
  - narration: 1-2 sentence spoken narration for this scene
  - visual_prompt: cinematic text-to-video prompt for Seedance (30-60 words).
    Describe the VISUAL scene vividly: camera angle, Minecraft blocks/mobs/items,
    lighting, action. Do NOT include text overlays or UI elements.
    Always write in present tense (e.g., "A player mines coal ore...").

Keep scenes 5-8 seconds of action each. The total video should be a clear,
beginner-friendly tutorial that covers the topic step by step.
Return ONLY valid JSON with no extra text."""


def generate_script(topic: str, api_key: str) -> dict:
    client = anthropic.Anthropic(api_key=api_key)

    response = client.messages.create(
        model="claude-opus-4-7",
        max_tokens=2048,
        thinking={"type": "adaptive"},
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"Write a Minecraft tutorial script about: {topic}",
            }
        ],
    )

    for block in response.content:
        if block.type == "text":
            raw = block.text.strip()
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:].strip()
            return json.loads(raw)

    raise ValueError("Claude returned no text block")


if __name__ == "__main__":
    import sys
    from dotenv import load_dotenv

    load_dotenv()
    topic = " ".join(sys.argv[1:]) or "how to mine diamonds efficiently"
    script = generate_script(topic, os.environ["ANTHROPIC_API_KEY"])
    print(json.dumps(script, indent=2))
