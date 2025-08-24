# twitter/core/gpt_engine.py
from typing import Optional, Iterable
from django.conf import settings
from django.core.cache import cache
import json
import openai
from prompts.models import PromptTemplate

openai.api_key = settings.OPENAI_API_KEY

DEFAULT_MODEL = "gpt-4o"
DEFAULT_TEMP = 0.7
DEFAULT_MAX_TOKENS = 300

CACHE_KEY = "twitter_active_prompts_v1"
CACHE_TTL = 60  # seconds – tweak if you like


def _load_active_twitter_prompts():
    """
    Returns (base_prompt_or_None, list_of_extra_prompts).
    Cached briefly to avoid hammering the DB.
    """
    cached = cache.get(CACHE_KEY)
    if cached:
        return cached

    qs = (
        PromptTemplate.objects
        .filter(app=PromptTemplate.App.TWITTER, is_active=True)
        .order_by("-updated_at")
    )
    base = qs.filter(category=PromptTemplate.Category.BASE).first()
    extras = list(qs.exclude(category=PromptTemplate.Category.BASE))
    cache.set(CACHE_KEY, (base, extras), CACHE_TTL)
    return base, extras


def invalidate_twitter_prompts_cache():
    """Call this after editing a Twitter PromptTemplate to refresh immediately."""
    cache.delete(CACHE_KEY)


def generate_tweet_text(*, prompt: str) -> Optional[str]:
    """
    Build messages from DB prompts and return a tweet string.
    - Uses the newest active BASE prompt for model/temp/max_tokens.
    - Concatenates all other active prompts as 'guidelines'.
    """
    base, extras = _load_active_twitter_prompts()

    model = (base.model_hint or DEFAULT_MODEL) if base else DEFAULT_MODEL
    temperature = float(base.temperature) if base else DEFAULT_TEMP
    max_tokens = int(base.max_tokens) if base else DEFAULT_MAX_TOKENS

    system = (
        (base.system_preamble or "").strip()
        if base and base.system_preamble
        else "You are a helpful assistant that writes clear, engaging tweets."
    )

    # Merge guidelines from base.template_text + all extras
    rules: list[str] = []
    if base and base.template_text:
        rules.append(base.template_text.strip())
    for p in extras:
        txt = (p.template_text or "").strip()
        if not txt:
            continue
        rules.append(f"{p.name}:\n{txt}" if p.name else txt)
    guidelines = "\n\n".join(rules).strip()

    user_chunks = []
    if guidelines:
        user_chunks.append(f"Guidelines:\n{guidelines}")
    user_chunks.append(f"User prompt:\n{prompt}" if prompt else "")
    user_text = "\n\n".join(user_chunks)

    messages = [
        # {"role": "system", "content": system},
        {"role": "user", "content": user_text},
    ]
    print("\n[GPT] model=", model, " temp=", temperature, " max_tokens=", max_tokens)
    print("[GPT] messages:")
    print(json.dumps(messages, indent=2, ensure_ascii=False)[:8000])  # avoid huge logs
    try:
        resp = openai.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return (resp.choices[0].message.content or "").strip()
    except Exception as e:
        # Log if you want; return None so the view can show an error
        print("GPT Error:", e)
        return None
