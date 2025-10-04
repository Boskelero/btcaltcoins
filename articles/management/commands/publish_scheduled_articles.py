# articles/management/commands/publish_scheduled_articles.py
import logging, time, requests
from typing import List, Optional, Dict, Any

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.conf import settings

from articles.models import Article
from articles.socialMedia import telegrambot, tweet_post
from telegram_bot.models import TelegramBot, TelegramMessage
from twitter_bot.models import TwitterBot, Tweet

logger = logging.getLogger(__name__)
DEFAULT_BATCH_SIZE = 50


def _ping_search_engines_by_sitemaps(sitemaps: list[str]) -> None:
    for sm in sitemaps or []:
        for tpl in (
            "https://www.google.com/ping?sitemap={s}",
            "https://www.bing.com/ping?sitemap={s}",
        ):
            url = tpl.format(s=sm)
            try:
                requests.get(url, timeout=5)
            except Exception as e:
                logger.info("Sitemap ping error (ignored): %s %s", url, e)


def _get_active_telegram_bot() -> Optional[TelegramBot]:
    return TelegramBot.objects.filter(is_active=True).order_by("id").first()


def _get_active_twitter_bot() -> Optional[TwitterBot]:
    return TwitterBot.objects.filter(is_active=True).order_by("id").first()


def _as_dict(value: Any) -> Dict[str, Any]:
    """
    Normalize results from social helpers:
    - allow dict (preferred) or string URL, or None.
    """
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        return {"ok": True, "tweet_url": value, "public_url": value}
    return {"ok": False}


class Command(BaseCommand):
    help = (
        "Publish due scheduled articles (publish_at <= now). "
        "One-time social push (if social_media_push=True and not social_pushed). "
        "Persists TelegramMessage/Tweet audit rows and stores public URLs on Article."
    )

    def add_arguments(self, parser):
        parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
        parser.add_argument(
            "--social-delay", type=int, default=10,
            help="Delay between Telegram and Tweet in seconds."
        )
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **opts):
        batch_size   = opts["batch_size"]
        social_delay = opts["social_delay"]
        dry_run      = opts["dry_run"]

        total_published = 0

        tg_bot = _get_active_telegram_bot()
        tw_bot = _get_active_twitter_bot()

        while True:
            now = timezone.now()

            with transaction.atomic():
                qs = (
                    Article.objects.select_for_update(skip_locked=True)
                    .filter(published=False, publish_at__lte=now)
                    .order_by("publish_at")[:batch_size]
                )
                items: List[Article] = list(qs)
                if not items:
                    break

                for art in items:
                    self.stdout.write(f"⏳ Due: {art.slug} ({art.publish_at})")
                    if dry_run:
                        continue

                    # Mark published + stamp once
                    art.published = True
                    if not art.published_at:
                        art.published_at = now
                    update_fields = ["published", "published_at"]

                    # Social (one-time, idempotent)
                    if art.social_media_push and not art.social_pushed:
                        tags = [t.name for t in art.tags.all()]
                        img  = art.cover_image.url if art.cover_image else None

                        # Telegram
                        tg_url_for_article = ""
                        if tg_bot:
                            tgr = _as_dict(
                                telegrambot(art.slug, art.title, art.preview_35, img, tags)
                            )
                            TelegramMessage.objects.create(
                                bot=tg_bot,
                                chat_id=getattr(settings, "TELEGRAM_CHAT_ID", ""),
                                message_id=tgr.get("message_id"),
                                text=tgr.get("caption", "") or f"{art.title}",
                                media_type=TelegramMessage.MediaType.PHOTO,
                                status=(
                                    TelegramMessage.Status.SENT
                                    if tgr.get("ok") else TelegramMessage.Status.FAILED
                                ),
                                error=tgr.get("error"),
                                sent_at=timezone.now() if tgr.get("ok") else None,
                            )
                            tg_url_for_article = tgr.get("public_url", "") or ""

                        if social_delay:
                            time.sleep(social_delay)

                        # Twitter
                        tw_url_for_article = ""
                        if tw_bot:
                            twr = _as_dict(
                                tweet_post(art.slug, art.title, art.preview_35, img, tags)
                            )
                            Tweet.objects.create(
                                bot=tw_bot,
                                text=twr.get("text", "") or f"{art.title}",
                                tweet_url=twr.get("tweet_url", "") or "",
                                tweet_id=str(twr.get("tweet_id") or ""),
                                is_published=bool(twr.get("ok")),
                            )
                            tw_url_for_article = twr.get("tweet_url", "") or ""

                        # stamp one-time social push on the Article
                        art.social_pushed = True
                        art.social_pushed_at = timezone.now()
                        art.telegram_url = tg_url_for_article
                        art.tweet_url    = tw_url_for_article
                        update_fields += ["social_pushed", "social_pushed_at", "telegram_url", "tweet_url"]

                    art.save(update_fields=update_fields)
                    total_published += 1

        self.stdout.write(self.style.SUCCESS(f"✅ Published this run: {total_published}"))

        # Ping sitemaps (ignore errors)
        try:
            _ping_search_engines_by_sitemaps(getattr(settings, "SITEMAP_URLS", []))
            self.stdout.write("🔔 Pinged search engines for sitemap(s).")
        except Exception as e:
            logger.info("Sitemap ping failure ignored: %s", e)
