# chatgpt/core/article_generator.py
import os
from typing import Optional, Tuple, Dict

from django.conf import settings
from django.utils.text import slugify
from openai import OpenAI

from articles.models import Article
from chatgpt.core.parsers import parse_content_fields
from prompts.models import PromptTemplate


def _get_openai_client() -> OpenAI:
    api_key = (
        getattr(settings, "OPENAI_API_KEY", None)
        or os.getenv("OPENAI_API_KEY")
        or os.getenv("OPENAI_KEY")
    )
    if not api_key:
        raise RuntimeError("OpenAI API key missing. Set OPENAI_API_KEY in env/settings.")
    return OpenAI(api_key=api_key)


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


from typing import Tuple, Optional, Dict
from django.conf import settings
from prompts.models import PromptTemplate

def generate_article(
    *,
    content_type: str,                 # e.g. "news", "editorial", "press_release"
    text_prompt: Optional[str] = None,
) -> Tuple[bool, str, Optional[Dict]]:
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

    # Normalize the requested category to match your stored categories
    cat = (content_type or "").strip().lower()
    if not cat:
        return False, "Content type is required.", None

    # Restrict to ChatGPT app prompts only
    APP = "chatgpt"
    CAT_BASE = "base"

    # 1) Collect active base prompts (ChatGPT app only), ordered by updated_at
    base_qs = (
        PromptTemplate.objects
        .filter(app=APP, category=CAT_BASE, is_active=True)
        .order_by("updated_at")
    )
    if not base_qs.exists():
        return False, "Base template(s) for ChatGPT not found.", None

    # 2) Collect active prompts for the requested content type (ChatGPT app only)
    type_qs = (
        PromptTemplate.objects
        .filter(app=APP, category=cat, is_active=True)
        .order_by("updated_at")
    )
    if not type_qs.exists():
        return False, f"Content template for '{cat}' in ChatGPT not found.", None

    # 3) Build the prompt text: all base + all type prompts (text only)
    base_texts = [p.template_text.strip() for p in base_qs if (p.template_text or "").strip()]
    type_texts = [p.template_text.strip() for p in type_qs if (p.template_text or "").strip()]
    if not base_texts:
        return False, "Base templates are empty.", None
    if not type_texts:
        return False, f"No non-empty templates found for '{cat}'.", None

    prompt = "\n\n".join(base_texts + type_texts)
    prompt += f"\n\n# User Text Prompt\n{text_prompt}"

    # 4) Temperature / Max tokens: take from the FIRST base prompt if present, else defaults
    first_base = base_qs.first()
    temperature = first_base.temperature if getattr(first_base, "temperature", None) is not None else 0.8
    max_tokens  = first_base.max_tokens  if getattr(first_base, "max_tokens",  None) is not None else 600
    print('This is the prompt before we send it to chatgpt \n', prompt)
    # 5) Call OpenAI
    try:
        client = _get_openai_client()
        rsp = client.chat.completions.create(
            model=getattr(settings, "OPENAI_API_MODEL", "gpt-4o"),
            messages=[
                {"role": "system", "content": "You are a helpful assistant specializing in article creation."},
                {"role": "user", "content": prompt},
            ],
            temperature=float(temperature),
            max_tokens=int(max_tokens),
        )
        gpt_raw = rsp.choices[0].message.content if rsp and rsp.choices else ""
    except Exception as err:
        return False, f"OpenAI error: {err}", None

    if not gpt_raw or not gpt_raw.strip():
        return False, "OpenAI returned empty content.", None

    # 6) Parse the output into fields your UI expects
    fields = parse_content_fields(gpt_raw)
    if not fields or not fields.get("content"):
        return False, "Failed to parse GPT output.", None

    # 7) Ensure unique title & slug suggestions (no DB save here)
    base_title = (fields.get("title") or "Untitled").strip()
    title_suggested, slug_suggested = _suggest_unique_slug_and_title(base_title)
    fields["title_suggested"] = title_suggested
    fields["slug_suggested"]  = slug_suggested

    return True, "Draft generated.", fields
