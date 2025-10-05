# btcaltcoins/chatgpt/utils/mindorbit.py
import logging, requests
from django.conf import settings

log = logging.getLogger(__name__)

def send_tg_reactions(tg_url: str, count: int = 10, chat_id: str | None = None):
    endpoint = getattr(settings, "MINDORBIT_REACT_ENDPOINT", None)
    api_key  = getattr(settings, "MINDORBIT_API_KEY", None)
    if not endpoint or not api_key:
        log.warning("MindOrbit not configured: endpoint=%r key=%r", endpoint, bool(api_key))
        return False, "MindOrbit is not configured"

    payload = {
        "tg_url": tg_url,      # the Telegram post URL
        "count": count,        # number of reactions
    }
    if chat_id:
        payload["chat_id"] = chat_id  # optional if your API supports it

    # Try common auth styles. Uncomment the one your server expects.
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",  # <-- option A (recommended)
        # "X-API-Key": api_key,                # <-- option B if your endpoint expects this
    }

    try:
        r = requests.post(endpoint, json=payload, headers=headers, timeout=20)
        r.raise_for_status()
        return True, r.json() if r.headers.get("content-type","").startswith("application/json") else r.text
    except requests.RequestException as e:
        log.exception("MindOrbit request failed")
        return False, str(e)

