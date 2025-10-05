# articles/management/commands/publish_scheduled_articles.py
import logging
import time
from typing import List, Optional

import requests
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from articles.models import Article
from telegram_bot.models import TelegramBot
from twitter_bot.models import TwitterBot
from articles.utils.social_push import push_social_for_article

logger = logging.getLogger(__name__)

DEFAULT_BATCH_SIZE = 50


def _ping_search_engines_by_sitemaps(sitemaps: List[str]) -> None:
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


class Command(BaseCommand):
    help = (
        "Publish due scheduled articles (publish_at <= now). "
        "One-time social push (if social_media_push=True and not social_pushed). "
        "Persists audit rows and stores public URLs on Article via the shared helper."
    )

    def add_arguments(self, parser):
        parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
        parser.add_argument(
            "--social-delay",
            type=int,
            default=10,
            help="Delay (sec) after a successful Telegram push.",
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

                    # Mark as published and stamp published_at if missing.
                    ts_now = timezone.now()
                    art.published = True
                    if not art.published_at:
                        art.published_at = ts_now

                    # Save first so the helper sees a persisted "published" article.
                    art.save(update_fields=["published", "published_at"])

                    # Social push (idempotent inside the helper).
                    if art.social_media_push and not art.social_pushed:
                        results = push_social_for_article(art, tg_bot=tg_bot, tw_bot=tw_bot)

                        # Optional spacing after a successful Telegram send (parity with old behavior).
                        if social_delay and results.get("tg", {}).get("ok"):
                            time.sleep(social_delay)

                    total_published += 1

        self.stdout.write(self.style.SUCCESS(f"✅ Published this run: {total_published}"))

        # Ping sitemaps (ignore errors)
        try:
            from django.conf import settings
            _ping_search_engines_by_sitemaps(getattr(settings, "SITEMAP_URLS", []))
            self.stdout.write("🔔 Pinged search engines for sitemap(s).")
        except Exception as e:
            logger.info("Sitemap ping failure ignored: %s", e)
