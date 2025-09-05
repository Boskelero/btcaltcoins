# image_generator/core/generator.py
from __future__ import annotations
from typing import Optional
import os
from django.conf import settings
from openai import OpenAI

# Lazy import to avoid circulars at module import time
def _get_style_text(style_id: Optional[int]) -> str:
    try:
        # Local import keeps core decoupled at import time
        from ..models import ImageStyle
    except Exception:
        return ""

    style = None
    if style_id:
        style = ImageStyle.objects.filter(pk=style_id, is_active=True).first()
    if not style:
        style = ImageStyle.objects.filter(is_active=True, is_default=True).first()

    if style and style.guide and style.guide.strip():
        return style.guide.strip()
    return ""

def _get_openai_client() -> OpenAI:
    api_key = (
        getattr(settings, "OPENAI_API_KEY", None)
        or os.getenv("OPENAI_API_KEY")
        or os.getenv("OPENAI_KEY")
    )
    if not api_key:
        raise RuntimeError("OpenAI API key missing. Set OPENAI_API_KEY in env/settings.")
    return OpenAI(api_key=api_key)

def generate_image(
    user_prompt: str,
    size: str = "1792x1024",
    *,
    style_id: Optional[int] = None,
    prefix: Optional[str] = None,
) -> Optional[str]:
    """
    Build the full prompt and request DALL·E 3.

    Args:
        user_prompt: The prompt the user typed.
        size: OpenAI image size string.
        style_id: Optional ImageStyle id; falls back to default active style.
        prefix: Optional global prefix block (e.g., active PromptTemplates).

    Returns:
        URL string or None on failure.
    """
    style_text = _get_style_text(style_id)

    blocks = [b for b in [prefix, style_text, user_prompt] if b]
    full_prompt = "\n\n".join(blocks)

    client = _get_openai_client()
    print("This is the Prompt before we send to ChatGPT:\n", full_prompt)
    try:
        rsp = client.images.generate(
            model="dall-e-3",
            prompt=full_prompt,
            size=size,
            n=1,
        )
        return rsp.data[0].url
    except Exception as e:
        print("[Image Generator] prompt-only failed:", e)
        return None
