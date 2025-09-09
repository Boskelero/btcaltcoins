# chatgpt/core/article_generator.py
import os
import json
import time
import random
import logging
from typing import Optional, Tuple, Dict, Any

from django.conf import settings
from django.utils.text import slugify
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_protect
from django.http import HttpRequest, HttpResponse
from django.template.loader import render_to_string

from openai import OpenAI

from articles.models import Article
from prompts.models import PromptTemplate
from chatgpt.core.parsers import parse_content_fields
from chatgpt.forms import ArticleDraftForm  # TODO: change this import if your form lives elsewhere

log = logging.getLogger(__name__)

# -----------------------------------------------------------------------------
# OpenAI client
# -----------------------------------------------------------------------------
def _get_openai_client() -> OpenAI:
    api_key = (
        getattr(settings, "OPENAI_API_KEY", None)
        or os.getenv("OPENAI_API_KEY")
        or os.getenv("OPENAI_KEY")
    )
    if not api_key:
        raise RuntimeError("OpenAI API key missing. Set OPENAI_API_KEY in env/settings.")
    return OpenAI(api_key=api_key)

# -----------------------------------------------------------------------------
# Prompt / parsing helpers
# -----------------------------------------------------------------------------
STRICT_FORMAT_HINT = """
Return ONLY a JSON object with these keys:
  "title": string,
  "content": string (HTML suitable for CKEditor),
  "meta_title": string,
  "meta_description": string,
  "tags": string (comma-separated).
No markdown fences, no prose, no extra keys.
"""

def _ask_openai(
    client: OpenAI,
    prompt: str,
    temperature: float,
    max_tokens: int,
    force_json: bool,
) -> str:
    """Single OpenAI call with optional response_format forcing JSON."""
    kwargs: Dict[str, Any] = dict(
        model=getattr(settings, "OPENAI_API_MODEL", "gpt-4o"),
        messages=[
            {"role": "system", "content": "You are a helpful assistant specializing in article creation."},
            {"role": "user", "content": prompt},
        ],
        temperature=float(temperature),
        max_tokens=int(max_tokens),
    )
    if force_json:
        kwargs["response_format"] = {"type": "json_object"}

    rsp = client.chat.completions.create(**kwargs)
    return rsp.choices[0].message.content if rsp and rsp.choices else ""

def _try_repair_to_fields(client: OpenAI, raw: str) -> Optional[Dict[str, Any]]:
    """
    Last resort: if the model returned non-JSON, try to coerce it into strict fields JSON.
    """
    # If it's already JSON, use it.
    try:
        return json.loads(raw)
    except Exception:
        pass

    try:
        repair = client.chat.completions.create(
            model=getattr(settings, "OPENAI_REPAIR_MODEL", "gpt-4o-mini"),
            messages=[
                {"role": "system", "content": "You convert messy text into strict JSON fields."},
                {"role": "user", "content": STRICT_FORMAT_HINT + "\n\n---\n" + raw},
            ],
            temperature=0.1,
            max_tokens=800,
            response_format={"type": "json_object"},
        )
        fixed = repair.choices[0].message.content if repair and repair.choices else ""
        return json.loads(fixed) if fixed else None
    except Exception as err:
        log.warning("Repair attempt failed: %s", err)
        return None

def _suggest_unique_slug_and_title(base_title: str) -> Tuple[str, str]:
    base_title = (base_title or "Untitled").strip()[:150] or "Untitled"
    title = base_title
    i = 1
    while Article.objects.filter(title=title).exists():
        i += 1
        title = f"{base_title} ({i})"

    base_slug = slugify(title) or "untitled"
    slug = base_slug
    j = 1
    while Article.objects.filter(slug=slug).exists():
        j += 1
        slug = f"{base_slug}-{j}"

    return title, slug

def _normalize_fields(fields: Dict[str, Any]) -> Dict[str, str]:
    """
    Ensure expected keys exist and are strings; fill missing with empty strings.
    """
    keys = ["title", "content", "meta_title", "meta_description", "tags"]
    out: Dict[str, str] = {}
    for k in keys:
        v = fields.get(k, "")
        out[k] = v if isinstance(v, str) else ("" if v is None else str(v))
    return out

# -----------------------------------------------------------------------------
# Public API
# -----------------------------------------------------------------------------
def generate_article(
    *,
    content_type: str,                 # e.g. "news", "editorial", "press_release"
    text_prompt: Optional[str] = None,
    retries: int = 2,                  # additional attempts after the first
) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """
    Generate a draft article (no DB writes).
    Returns: (ok, message, fields_dict_or_none)

    fields = {
      "title": "...",
      "content": "...",
      "meta_title": "...",
      "meta_description": "...",
      "tags": "tag1, tag2",
      "title_suggested": "...",
      "slug_suggested": "..."
    }
    """
    if not text_prompt:
        return False, "Provide a text prompt.", None

    cat = (content_type or "").strip().lower()
    if not cat:
        return False, "Content type is required.", None

    APP = "chatgpt"
    CAT_BASE = "base"

    # 1) Gather prompts
    base_qs = (
        PromptTemplate.objects
        .filter(app=APP, category=CAT_BASE, is_active=True)
        .order_by("updated_at")
    )
    if not base_qs.exists():
        return False, "Base template(s) for ChatGPT not found.", None

    type_qs = (
        PromptTemplate.objects
        .filter(app=APP, category=cat, is_active=True)
        .order_by("updated_at")
    )
    if not type_qs.exists():
        return False, f"Content template for '{cat}' in ChatGPT not found.", None

    base_texts = [p.template_text.strip() for p in base_qs if (p.template_text or "").strip()]
    type_texts = [p.template_text.strip() for p in type_qs if (p.template_text or "").strip()]
    if not base_texts:
        return False, "Base templates are empty.", None
    if not type_texts:
        return False, f"No non-empty templates found for '{cat}'.", None

    core_prompt = "\n\n".join(base_texts + type_texts) + f"\n\n# User Text Prompt\n{text_prompt}"
    first_base = base_qs.first()
    base_temp = first_base.temperature if getattr(first_base, "temperature", None) is not None else 0.8
    base_max  = first_base.max_tokens  if getattr(first_base, "max_tokens",  None) is not None else 600

    client = _get_openai_client()

    attempts = max(1, int(retries) + 1)
    gpt_raw = ""
    last_err: Optional[str] = None

    for i in range(attempts):
        force_json = (i >= 1)                     # force JSON on retries
        temp      = max(0.1, base_temp - 0.2 * i) # cool down a bit
        max_tok   = min(4000, base_max + 400 * i) # more room each retry
        prompt    = core_prompt if i == 0 else (core_prompt + "\n\n" + STRICT_FORMAT_HINT)

        try:
            if settings.DEBUG:
                log.debug("AI attempt %d/%d | temp=%.2f, max=%d, force_json=%s",
                          i + 1, attempts, temp, max_tok, force_json)
            gpt_raw = _ask_openai(client, prompt, temp, max_tok, force_json)
        except Exception as err:
            last_err = f"OpenAI error: {err}"
            if i < attempts - 1:
                time.sleep(0.8 * (i + 1) + random.uniform(0, 0.4))
                continue
            return False, last_err, None

        if not gpt_raw or not gpt_raw.strip():
            last_err = "OpenAI returned empty content."
            if i < attempts - 1:
                time.sleep(0.6 * (i + 1))
                continue
            return False, last_err, None

        # Parse → prefer JSON when forced, else use your parser (with repair fallback)
        fields: Optional[Dict[str, Any]] = None

        if force_json:
            try:
                fields = json.loads(gpt_raw)
            except Exception:
                fields = None

        if not fields:
            fields = parse_content_fields(gpt_raw)

        if (not fields or not fields.get("content")) and i == attempts - 1:
            repaired = _try_repair_to_fields(client, gpt_raw)
            if repaired and repaired.get("content"):
                fields = repaired

        if fields and fields.get("content"):
            fields = _normalize_fields(fields)
            base_title = (fields.get("title") or "Untitled").strip()
            title_suggested, slug_suggested = _suggest_unique_slug_and_title(base_title)
            fields["title_suggested"] = title_suggested
            fields["slug_suggested"]  = slug_suggested
            return True, "Draft generated.", fields

        last_err = "Failed to parse GPT output."
        if i < attempts - 1:
            time.sleep(0.6 * (i + 1) + random.uniform(0, 0.4))

    return False, last_err or "Generation failed.", None


