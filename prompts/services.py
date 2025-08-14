from collections import defaultdict
from typing import Iterable, Dict, List, Tuple
from .models import PromptTemplate

def safe_format(txt: str, vars: Dict) -> str:
    return txt.format_map(defaultdict(str, **(vars or {})))

def build_prompt(app: str, categories: Iterable[str], vars: Dict | None = None
                 ) -> Tuple[List[dict], Dict[str, int | float | str]]:
    """
    Returns (messages, params) for OpenAI.
    - messages: list of {"role": "...", "content": "..."}
    - params: {"temperature": ..., "max_tokens": ..., "model_hint": ...} from the last category prompt if present
    Concatenates all active 'base' (if requested) + specific categories for the given app.
    """
    cats = list(categories)
    qs = PromptTemplate.objects.filter(app=app, category__in=cats, is_active=True).order_by("updated_at")

    system_chunks, user_chunks = [], []
    params: Dict[str, int | float | str] = {}

    for p in qs:
        if p.system_preamble:
            system_chunks.append(p.system_preamble)
        user_chunks.append(p.template_text)
        # keep the *last* prompt’s knobs if you like, or merge with your own logic
        params = {
            "temperature": p.temperature,
            "max_tokens": p.max_tokens,
            "model_hint": p.model_hint or "",
        }

    if not system_chunks and not user_chunks:
        return ([{"role": "user", "content": "Write an article."}], {"temperature": 0.8, "max_tokens": 1200})

    messages = []
    if system_chunks:
        messages.append({"role": "system", "content": "\n\n".join(system_chunks)})
    messages.append({"role": "user", "content": safe_format("\n\n".join(user_chunks), vars or {})})
    return messages, params
