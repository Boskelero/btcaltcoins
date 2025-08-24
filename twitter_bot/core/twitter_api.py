# twitter_bot/core/twitter_api.py
from __future__ import annotations

import os
import re
from io import BytesIO
from tempfile import NamedTemporaryFile
from typing import Dict, Optional

from PIL import Image
import tweepy
from django.conf import settings


__all__ = [
    "TwitterAPIError",
    "post_tweet",
    "delete_tweet",
    "parse_tweet_id_from_url",
]


class TwitterAPIError(Exception):
    """Raised when Twitter API operations fail."""


# ---- Internal helpers -------------------------------------------------------

_REQUIRED_KEYS = (
    "TWITTER_API_KEY",
    "TWITTER_API_KEY_SECRET",
    "TWITTER_ACCESS_TOKEN",
    "TWITTER_ACCESS_TOKEN_SECRET",
    "TWITTER_BEARER_TOKEN",
)

def _require_credentials() -> None:
    missing = [k for k in _REQUIRED_KEYS if not getattr(settings, k, None)]
    if missing:
        raise TwitterAPIError(
            f"Missing Twitter credentials in settings: {', '.join(missing)}"
        )

def _get_v1_api() -> tweepy.API:
    """OAuth 1.0a client, needed for media upload & verify_credentials."""
    auth = tweepy.OAuth1UserHandler(
        consumer_key=settings.TWITTER_API_KEY,
        consumer_secret=settings.TWITTER_API_KEY_SECRET,
        access_token=settings.TWITTER_ACCESS_TOKEN,
        access_token_secret=settings.TWITTER_ACCESS_TOKEN_SECRET,
    )
    return tweepy.API(auth, wait_on_rate_limit=False)

def _get_v2_client() -> tweepy.Client:
    """Twitter API v2 client, used for create/delete tweet."""
    return tweepy.Client(
        bearer_token=settings.TWITTER_BEARER_TOKEN,
        consumer_key=settings.TWITTER_API_KEY,
        consumer_secret=settings.TWITTER_API_KEY_SECRET,
        access_token=settings.TWITTER_ACCESS_TOKEN,
        access_token_secret=settings.TWITTER_ACCESS_TOKEN_SECRET,
        wait_on_rate_limit=False,
    )

def _upload_media_from_bytes(api: tweepy.API, image_bytes: bytes) -> str:
    """Upload image via v1.1, return media_id string."""
    # Normalize to JPEG, modest size (keeps aspect ratio)
    img = Image.open(BytesIO(image_bytes))
    if img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    max_w = 1200
    if img.width > max_w:
        ratio = max_w / float(img.width)
        img = img.resize((max_w, int(img.height * ratio)))

    with NamedTemporaryFile(delete=False, suffix=".jpg") as tmp:
        tmp_path = tmp.name
    try:
        img.save(tmp_path, format="JPEG", quality=85, optimize=True)
        media = api.media_upload(filename=tmp_path)
        return media.media_id_string
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass

_TWEET_ID_RE = re.compile(r"(?:twitter\.com|x\.com)/[^/]+/status/(\d+)")

def parse_tweet_id_from_url(url: str) -> Optional[str]:
    if not url:
        return None
    m = _TWEET_ID_RE.search(url)
    return m.group(1) if m else None


# ---- Public API -------------------------------------------------------------

def post_tweet(text: str, image_bytes: Optional[bytes] = None) -> Dict[str, str]:
    """
    Post a tweet. Returns {"tweet_id": "...", "tweet_url": "..."}.

    Raises TwitterAPIError on failure.
    """
    _require_credentials()
    if not (text or image_bytes):
        raise TwitterAPIError("Tweet must include text or an image.")

    api = _get_v1_api()       # for media upload + username
    client = _get_v2_client() # for creating tweet

    media_ids = None
    try:
        if image_bytes:
            media_id = _upload_media_from_bytes(api, image_bytes)
            media_ids = [media_id]

        resp = client.create_tweet(text=text or "", media_ids=media_ids)
        # resp.data looks like {"id": "<tweet_id>", "text": "..."}
        if not getattr(resp, "data", None) or "id" not in resp.data:
            raise TwitterAPIError("Twitter did not return a tweet id.")

        tweet_id = resp.data["id"]

        # Build URL with the bot's username (from v1.1)
        user = api.verify_credentials()
        username = getattr(user, "screen_name", None) or getattr(user, "name", "me")
        tweet_url = f"https://twitter.com/{username}/status/{tweet_id}"

        return {"tweet_id": tweet_id, "tweet_url": tweet_url}

    except tweepy.TweepyException as e:
        # Try to surface v2 error payloads
        msg = _extract_tweepy_error(e)
        raise TwitterAPIError(f"Twitter post failed: {msg}") from e
    except Exception as e:
        raise TwitterAPIError(f"Twitter post failed: {e}") from e


def delete_tweet(tweet_id: str) -> None:
    """
    Delete a tweet by ID. Raises TwitterAPIError on failure.
    """
    _require_credentials()
    client = _get_v2_client()

    try:
        resp = client.delete_tweet(tweet_id)
        # Expect resp.data == {"deleted": True}
        if not getattr(resp, "data", None) or not resp.data.get("deleted", False):
            raise TwitterAPIError("Twitter did not confirm deletion.")
    except tweepy.TweepyException as e:
        msg = _extract_tweepy_error(e)
        raise TwitterAPIError(f"Twitter delete failed: {msg}") from e
    except Exception as e:
        raise TwitterAPIError(f"Twitter delete failed: {e}") from e


# ---- Error parsing ----------------------------------------------------------

def _extract_tweepy_error(e: tweepy.TweepyException) -> str:
    """
    Attempt to pull a meaningful message from Tweepy exceptions.
    """
    # e.response may be a requests.Response-like object
    resp = getattr(e, "response", None)
    if resp is not None:
        try:
            data = resp.json()
            # Common fields in v2 error responses
            if isinstance(data, dict):
                return (
                    data.get("detail")
                    or data.get("title")
                    or (data.get("errors") or [{}])[0].get("message")
                    or str(e)
                )
        except Exception:
            pass
    return str(e)
