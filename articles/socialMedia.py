# articles/socialMedia.py
import os, tempfile
from io import BytesIO
import requests, tweepy
from PIL import Image
from django.conf import settings
# articles/socialMedia.py
import os
import tempfile
from io import BytesIO
import html

import requests
import tweepy
from PIL import Image
from django.conf import settings

TELEGRAM_BOT_TOKEN = getattr(settings, "TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID   = getattr(settings, "TELEGRAM_CHAT_ID", "")
SITE_BASE_URL      = getattr(settings, "SITE_BASE_URL", "https://www.btcaltcoins.com")
FALLBACK_IMAGE     = getattr(
    settings, "SOCIAL_FALLBACK_IMAGE",
    "https://storage.googleapis.com/btcaltcoins-static-prod/images/logo/if-no-image-this-is-base.png",
)
HTTP_TIMEOUT = 8  # seconds
CAPTION_LIMIT = 1024  # Telegram photo caption limit


def _trim_to_limit(s: str, limit: int) -> str:
    if len(s) <= limit:
        return s
    # hard cut, try not to cut mid-word
    cut = s[:limit]
    last_space = cut.rfind(" ")
    return (cut[:last_space] if last_space > 0 else cut) + "…"


def telegrambot(article_slug, article_title, preview_35, cover_image, article_tags):
    """
    Sends to Telegram via Bot API/sendPhoto.

    Returns dict:
    {
      "ok": True/False,
      "message_id": int|None,
      "public_url": str|None,
      "caption": str,
      "error": str|None
    }
    """
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return {
            "ok": False, "message_id": None, "public_url": None,
            "caption": "", "error": "No token/chat id"
        }

    # Build URL & caption (escape HTML!)
    url = (
        f"{SITE_BASE_URL}/article/{article_slug}"
        f"/?utm_source=telegram&utm_medium=social&utm_campaign=telegram_post"
    )
    tags = " ".join(f"#{(t or '').replace(' ', '')}" for t in (article_tags or []) if t)

    safe_title   = html.escape(article_title or "")
    safe_preview = html.escape(" ".join((preview_35 or "").split()[:25]) + "…")
    safe_url     = html.escape(url)

    caption = f"<b>{safe_title}</b>\n\n{safe_preview}\n\n<a href='{safe_url}'>Read more</a>"
    if tags:
        caption += f"\n\n{tags}"
    caption = _trim_to_limit(caption, CAPTION_LIMIT)

    img_uri = cover_image or FALLBACK_IMAGE

    try:
        # Download & normalize the image → JPEG
        res = requests.get(img_uri, timeout=HTTP_TIMEOUT)
        res.raise_for_status()

        img = Image.open(BytesIO(res.content))
        if img.mode in ("RGBA", "P", "LA"):
            img = img.convert("RGB")
        img = img.resize((500, 250))

        buf = BytesIO()
        img.save(buf, format="JPEG")
        buf.seek(0)

        api_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendPhoto"
        files = {
            # filename + mime helps some gateways
            "photo": ("cover.jpg", buf, "image/jpeg"),
        }
        data = {
            "chat_id": str(TELEGRAM_CHAT_ID),  # numeric like -100... is fine
            "caption": caption,
            "parse_mode": "HTML",
        }

        r = requests.post(api_url, files=files, data=data, timeout=HTTP_TIMEOUT)
        # Telegram may respond 200 with {"ok":false,...}, so don't only rely on HTTP code
        try:
            payload = r.json()
        except Exception:
            r.raise_for_status()
            return {
                "ok": False, "message_id": None, "public_url": None,
                "caption": caption, "error": f"Non-JSON response: {r.text[:300]}"
            }

        if not payload.get("ok"):
            # Provide Telegram's exact error for debugging (e.g., "Bad Request: ...")
            return {
                "ok": False, "message_id": None, "public_url": None,
                "caption": caption, "error": payload.get("description", "Unknown Telegram error")
            }

        msg = payload.get("result", {})
        msg_id = msg.get("message_id")

        public_url = None
        # You only get a public URL if chat has @username; for numeric -100... there is none
        # (You can still store message_id for deep-link or admin tools.)
        if str(TELEGRAM_CHAT_ID).startswith("@") and msg_id:
            public_url = f"https://t.me/{TELEGRAM_CHAT_ID[1:]}/{msg_id}"

        return {"ok": True, "message_id": msg_id, "public_url": public_url, "caption": caption, "error": None}

    except Exception as e:
        return {"ok": False, "message_id": None, "public_url": None, "caption": caption, "error": str(e)}


def tweet_post(article_slug, article_title, preview_35, cover_image, article_tags):
    """
    Sends a tweet with one image. Returns dict:
    {
      "ok": True/False,
      "tweet_id": str|None,
      "tweet_url": str|None,
      "text": str,
      "error": str|None
    }
    """
    try:
        img_uri = cover_image or FALLBACK_IMAGE
        r = requests.get(img_uri, timeout=HTTP_TIMEOUT)
        r.raise_for_status()
        img = Image.open(BytesIO(r.content)).resize((500, 250))
        if img.mode in ("RGBA", "P", "LA"):
            img = img.convert("RGB")

        tmp_path = None
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp:
            img.save(tmp, format="JPEG")
            tmp_path = tmp.name

        # v1.1 upload
        auth_v1 = tweepy.OAuth1UserHandler(
            consumer_key=settings.TWITTER_API_KEY,
            consumer_secret=settings.TWITTER_API_KEY_SECRET,
            access_token=settings.TWITTER_ACCESS_TOKEN,
            access_token_secret=settings.TWITTER_ACCESS_TOKEN_SECRET,
        )
        api_v1 = tweepy.API(auth_v1)
        media_id = api_v1.media_upload(filename=tmp_path).media_id_string

        # v2 create
        client = tweepy.Client(
            bearer_token=settings.TWITTER_BEARER_TOKEN,
            consumer_key=settings.TWITTER_API_KEY,
            consumer_secret=settings.TWITTER_API_KEY_SECRET,
            access_token=settings.TWITTER_ACCESS_TOKEN,
            access_token_secret=settings.TWITTER_ACCESS_TOKEN_SECRET,
        )

        tags = " ".join(f"#{t.replace(' ', '')}" for t in (article_tags or []) if t)
        url = f"{SITE_BASE_URL}/article/{article_slug}/?utm_source=twitter&utm_medium=social&utm_campaign=twitter_post"
        short = " ".join((preview_35 or "").split()[:12]) + "..."
        text = f"{article_title}\n\n{short}\n\n{tags}\n\n{url}".strip()

        resp = client.create_tweet(text=text, media_ids=[media_id])
        tweet_id = resp.data.get("id")
        username = api_v1.verify_credentials().screen_name if tweet_id else None
        tweet_url = f"https://twitter.com/{username}/status/{tweet_id}" if username and tweet_id else None

        return {"ok": True, "tweet_id": tweet_id, "tweet_url": tweet_url, "text": text, "error": None}

    except Exception as e:
        return {"ok": False, "tweet_id": None, "tweet_url": None, "text": "", "error": str(e)}
    finally:
        try:
            if tmp_path and os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception:
            pass
