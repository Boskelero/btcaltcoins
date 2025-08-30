# image_generator/core/generator.py
from __future__ import annotations
from typing import Optional
import os
from django.conf import settings
from openai import OpenAI

def _get_openai_client() -> OpenAI:
    api_key = (
        getattr(settings, "OPENAI_API_KEY", None)
        or os.getenv("OPENAI_API_KEY")
        or os.getenv("OPENAI_KEY")
    )
    if not api_key:
        raise RuntimeError("OpenAI API key missing. Set OPENAI_API_KEY in env/settings.")
    return OpenAI(api_key=api_key)

def generate_image(prompt: str, size: str = "1792x1024") -> Optional[str]:
    """
    Prompt → Image (URL) using DALL·E 3.
    Returns image URL string, or None on failure.
    """
    client = _get_openai_client()
    print('This is the Prompt before we send to Chatgpt: \n', prompt)
    try:
        rsp = client.images.generate(
            model="dall-e-3",
            prompt=prompt,
            size=size,
            n=1,
        )
        return rsp.data[0].url
    except Exception as e:
        print("[Image Generator] prompt-only failed:", e)
        return None
