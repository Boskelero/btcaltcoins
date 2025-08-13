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

    # 1) Collect all active base prompts + category prompts
    base_prompts = PromptTemplate.objects.filter(category="base", is_active=True).order_by("updated_at")
    type_prompts = PromptTemplate.objects.filter(category=content_type, is_active=True).order_by("updated_at")
    if not base_prompts.exists():
        return False, "Base template(s) not found.", None
    if not type_prompts.exists():
        return False, f"Content template for '{content_type}' not found.", None

    parts = [p.template_text for p in base_prompts] + [p.template_text for p in type_prompts]


    prompt = "\n\n".join(parts)
    

    # Add user text at the end
    prompt += f"\n\n# User Text Prompt\n{text_prompt}"
    print('This is what is being sent to chatgpt prompt \n', prompt)
    # 2) Call OpenAI
    try:
        client = _get_openai_client()
        rsp = client.chat.completions.create(
            model=getattr(settings, "OPENAI_API_MODEL", "gpt-4o"),
            messages=[
                {"role": "system", "content": "You are a helpful assistant specializing in article creation."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.8,
            max_tokens=600,
        )
        gpt_raw = rsp.choices[0].message.content if rsp and rsp.choices else ""
        print('gpt_raw \n', gpt_raw)
    except Exception as err:
        return False, f"OpenAI error: {err}", None

    if not gpt_raw or not gpt_raw.strip():
        return False, "OpenAI returned empty content.", None

    # 3) Parse the output into fields your UI expects
    fields = parse_content_fields(gpt_raw)
    if not fields or not fields.get("content"):
        return False, "Failed to parse GPT output.", None

    # 4) Ensure unique title & slug suggestions (no DB save here)
    base_title = (fields.get("title") or "Untitled").strip()
    title_suggested, slug_suggested = _suggest_unique_slug_and_title(base_title)

    fields["title_suggested"] = title_suggested
    fields["slug_suggested"] = slug_suggested
    return True, "Draft generated.", fields
