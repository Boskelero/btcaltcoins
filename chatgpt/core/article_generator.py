
# chatgpt/core/article_generator.py
import os
from typing import Optional, Tuple, Dict

from django.conf import settings
from django.utils.text import slugify

from openai import OpenAI

from articles.models import Article
from chatgpt.core.parsers import parse_content_fields  # your existing parser


def _get_openai_client() -> OpenAI:
    api_key = getattr(settings, "OPENAI_API_KEY", None) or os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_KEY")
    if not api_key:
        raise RuntimeError("OpenAI API key missing. Set OPENAI_API_KEY in env/settings.")
    return OpenAI(api_key=api_key)


def _suggest_unique_slug_and_title(base_title: str) -> Tuple[str, str]:
    """
    Suggest a unique title and slug without saving anything.
    If the base title collides, append a numeric suffix.
    """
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


# ════════════════════════════════════════════════════════════════════════
# 1.  Article REGENERATOR
# ════════════════════════════════════════════════════════════════════════

def generate_article(
    *,
    content_type: str,                 # e.g. "news", "editorial", "press_release"
    text_prompt: Optional[str] = None,
    article_url: Optional[str] = None,
) -> Tuple[bool, str, Optional[Dict]]:
    """
    Generate a draft article (no DB writes).
    Returns: (ok, message, fields_dict_or_none)

    fields = {
      "title": "...",
      "summary": "...",
      "content": "...",
      "meta_title": "...",
      "meta_description": "...",
      "tags": "tag1, tag2",
      "title_suggested": "...",   # unique
      "slug_suggested": "..."
    }
    """
    if not (text_prompt or article_url):
        return False, "Provide a URL or a text prompt.", None

    # Build prompt
    user_parts = []
    user_parts.append(
        f"Write a {content_type or 'article'} suitable for a Web3/finance publication. "
        "Produce clear sections: Title, Summary, Content, Meta-Title, Meta-Description, and Tags (comma-separated)."
    )
    if article_url:
        user_parts.append(f"Source URL: {article_url}")
    if text_prompt:
        user_parts.append(f"User Prompt:\n{text_prompt}")
    prompt = "\n\n".join(user_parts)

    # Call OpenAI
    try:
        client = _get_openai_client()
        rsp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "You are a helpful assistant specializing in article creation."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.8,
            max_tokens=1200,
        )
        gpt_raw = rsp.choices[0].message.content if rsp and rsp.choices else ""
    except Exception as err:
        return False, f"OpenAI error: {err}", None

    if not gpt_raw or not gpt_raw.strip():
        return False, "OpenAI returned empty content.", None

    # fields = parse_content_fields(gpt_raw)  # must return dict with keys above
    # if not fields or not fields.get("content"):
    #     return False, "Failed to parse GPT output.", None

    # base_title = (fields.get("title") or "Untitled").strip()
    # title_suggested, slug_suggested = _suggest_unique_slug_and_title(base_title)

    # fields["title_suggested"] = title_suggested
    # fields["slug_suggested"] = slug_suggested
    return True, "Draft generated.", gpt_raw




