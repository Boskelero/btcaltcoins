# articles/utils/social_push.py
from __future__ import annotations
import logging
from django.utils import timezone
from django.conf import settings

from articles.socialMedia import telegrambot, tweet_post
from telegram_bot.models import TelegramMessage, TelegramBot
from twitter_bot.models import Tweet, TwitterBot

log = logging.getLogger(__name__)

def _as_dict(v):
    if isinstance(v, dict): return v
    if isinstance(v, str):  return {"ok": True, "tweet_url": v, "public_url": v}
    return {"ok": False}

def push_social_for_article(article, *, tg_bot: TelegramBot|None=None, tw_bot: TwitterBot|None=None,
                            do_tg: bool=True, do_tw: bool=True) -> dict:
    """
    Sends Telegram/Twitter for a just-published article, stamps the article so it won't double-post.
    Returns {"tg": {...}, "tw": {...}} with "ok" flags and urls/ids.
    """
    results = {"tg": {"ok": False}, "tw": {"ok": False}}

    # Guards
    if not (article and article.published and getattr(article, "social_media_push", False)):
        return results
    if getattr(article, "social_pushed", False):
        return results

    # Collect fields
    tags = [t.name for t in getattr(article, "tags", []).all()] if hasattr(article, "tags") else []
    img  = article.cover_image.url if getattr(article, "cover_image", None) else None

    # Telegram
    if do_tg:
        try:
            tg_res = _as_dict(telegrambot(article.slug, article.title, article.preview_35, img, tags))
        except Exception as e:
            tg_res = {"ok": False, "error": str(e)}
            log.warning("Telegram send failed: %s", e)
        results["tg"] = tg_res

        # Audit row
        try:
            TelegramMessage.objects.create(
                bot=tg_bot,
                chat_id=getattr(settings, "TELEGRAM_CHAT_ID", ""),
                message_id=tg_res.get("message_id"),
                text=tg_res.get("caption", "") or f"{article.title}",
                media_type=TelegramMessage.MediaType.PHOTO,
                status=(TelegramMessage.Status.SENT if tg_res.get("ok") else TelegramMessage.Status.FAILED),
                error=tg_res.get("error"),
                sent_at=timezone.now() if tg_res.get("ok") else None,
            )
        except Exception as e:
            log.info("Telegram audit create failed (ignored): %s", e)

    # Twitter
    if do_tw:
        try:
            tw_res = _as_dict(tweet_post(article.slug, article.title, article.preview_35, img, tags))
        except Exception as e:
            tw_res = {"ok": False, "error": str(e)}
            log.warning("Twitter send failed: %s", e)
        results["tw"] = tw_res

        try:
            Tweet.objects.create(
                bot=tw_bot,
                text=tw_res.get("text", "") or f"{article.title}",
                tweet_url=tw_res.get("tweet_url", "") or "",
                tweet_id=str(tw_res.get("tweet_id") or ""),
                is_published=bool(tw_res.get("ok")),
            )
        except Exception as e:
            log.info("Twitter audit create failed (ignored): %s", e)

    # Stamp the article
    article.social_pushed = True
    article.social_pushed_at = timezone.now()
    article.telegram_url = results["tg"].get("public_url") or ""
    article.tweet_url = results["tw"].get("tweet_url") or ""
    try:
        article.save(update_fields=["social_pushed", "social_pushed_at", "telegram_url", "tweet_url"])
    except Exception as e:
        log.warning("Failed stamping social push on article %s: %s", article.pk, e)

    return results
