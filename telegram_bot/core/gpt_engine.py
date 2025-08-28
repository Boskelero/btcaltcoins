# telegram_bot/core/gpt_engine.py
from typing import Optional
import json
import openai
from django.conf import settings
from django.core.cache import cache
from prompts.models import PromptTemplate

openai.api_key = settings.OPENAI_API_KEY

DEFAULT_MODEL = "gpt-4o"
DEFAULT_TEMP = 0.7
DEFAULT_MAX_TOKENS = 500  # <- per your request

CACHE_KEY = "telegram_active_prompts_v1"
CACHE_TTL = 60  # seconds


def _load_active_telegram_prompts():
    """
    Returns (base_prompt_or_None, list_of_extra_prompts).
    Cached briefly to avoid hammering the DB.
    """
    cached = cache.get(CACHE_KEY)
    if cached:
        return cached

    qs = (
        PromptTemplate.objects
        .filter(app=PromptTemplate.App.TELEGRAM, is_active=True)
        .order_by("-updated_at")
    )
    base = qs.filter(category=PromptTemplate.Category.BASE).first()
    extras = list(qs.exclude(category=PromptTemplate.Category.BASE))
    cache.set(CACHE_KEY, (base, extras), CACHE_TTL)
    return base, extras


def invalidate_telegram_prompts_cache():
    """Call this after editing a Telegram PromptTemplate to refresh immediately."""
    cache.delete(CACHE_KEY)


def generate_message_text(*, prompt: str) -> Optional[str]:
    """
    Build messages from DB prompts and return a Telegram message string.
    - Uses the newest active BASE prompt for model/temp/max_tokens.
    - Concatenates all other active prompts (+ base.template_text) as 'guidelines'.
    - Does NOT include system_preamble at all.
    """
    base, extras = _load_active_telegram_prompts()

    # Params from BASE (or defaults)
    model = (base.model_hint or DEFAULT_MODEL) if base else DEFAULT_MODEL
    temperature = float(base.temperature) if base else DEFAULT_TEMP
    max_tokens = int(base.max_tokens) if base else DEFAULT_MAX_TOKENS

    # Merge guidelines: base.template_text + extras.template_text, but NOT system_preamble
    rules: list[str] = []
    if base and base.template_text:
        rules.append(base.template_text.strip())
    for p in extras:
        txt = (p.template_text or "").strip()
        if not txt:
            continue
        rules.append(f"{p.name}:\n{txt}" if p.name else txt)
    guidelines = "\n\n".join(rules).strip()

    # Build a single user message
    parts = []
    if guidelines:
        parts.append(f"Guidelines:\n{guidelines}")
    parts.append(f"User prompt:\n{prompt}" if prompt else "")
    user_text = "\n\n".join([p for p in parts if p]).strip()

    messages = [
        # No system message by design
        {"role": "user", "content": user_text},
    ]

    # Debug log (safe length)
    print("\n[GPT/TG] model=", model, " temp=", temperature, " max_tokens=", max_tokens)
    print("[GPT/TG] messages:")
    print(json.dumps(messages, indent=2, ensure_ascii=False)[:8000])

    try:
        resp = openai.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return (resp.choices[0].message.content or "").strip()
    except Exception as e:
        print("Telegram GPT Error:", e)
        return None
