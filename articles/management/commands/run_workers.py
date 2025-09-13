# articles/management/commands/run_workers.py
from __future__ import annotations

import asyncio
import os
import re
from datetime import timedelta
from typing import Optional

from asgiref.sync import sync_to_async
from django.core.management.base import BaseCommand
from django.utils import timezone

# Telethon (optional — we’ll run only if env is present)
from telethon import TelegramClient, events
from telethon.sessions import StringSession

# Your app imports
from articles.models import Article
from articles.socialMedia import telegrambot, tweet_post
from articles.core.google_doc_processor import (
    fetch_google_doc_data,
    save_article_from_google_doc,
)

GOOGLE_DOCS_PATTERN = r"https://docs\.google\.com/document/d/[\w-]+"
DEFAULT_GROUP_ID = -4909796015  # your “Handle google docs” group


class Command(BaseCommand):
    help = "Run all background workers: Telegram listener + scheduled publisher + unpin-expired."

    def add_arguments(self, parser):
        parser.add_argument(
            "--pub-interval",
            type=int,
            default=60,
            help="Seconds between checks for scheduled publishing (default: 60)",
        )
        parser.add_argument(
            "--unpin-interval",
            type=int,
            default=120,
            help="Seconds between checks for unpinning expired articles (default: 120)",
        )

    # ────────────────────────────────────────────────────────────────────
    # Telegram listener
    # ────────────────────────────────────────────────────────────────────
    async def telegram_task(self) -> None:
        """
        Listens for Google Docs links in a Telegram group and schedules article creation.
        If credentials are missing, this task simply returns (no crash).
        """
        string_session = os.getenv("TELEGRAM_STRING_SESSION")
        api_id = os.getenv("TELEGRAM_API_ID")
        api_hash = os.getenv("TELEGRAM_API_HASH")

        if not (string_session and api_id and api_hash):
            self.stdout.write(self.style.WARNING(
                "[telegram] Missing TELEGRAM_* env vars; Telegram listener disabled."
            ))
            return

        try:
            api_id_int = int(api_id)
        except Exception:
            self.stdout.write(self.style.WARNING(
                "[telegram] TELEGRAM_API_ID must be an integer; Telegram listener disabled."
            ))
            return

        group_id = int(os.getenv("TELEGRAM_GROUP_ID", DEFAULT_GROUP_ID))

        client = TelegramClient(
            session=StringSession(string_session),
            api_id=api_id_int,
            api_hash=api_hash,
        )

        async def process_google_doc(url: str, publish_time) -> Optional[Article]:
            self.stdout.write(f"[telegram] 📡 Processing Google Doc: {url}")
            # fetch is sync; save uses ORM: wrap with sync_to_async
            doc = await asyncio.to_thread(fetch_google_doc_data, url)
            return await sync_to_async(save_article_from_google_doc)(
                doc, publish_time=publish_time
            )

        @client.on(events.NewMessage(chats=group_id))
        async def handler(event):
            text = event.raw_text or ""
            doc_urls = re.findall(GOOGLE_DOCS_PATTERN, text)
            if not doc_urls:
                return

            await event.reply(f"📥 {len(doc_urls)} Google Doc(s) received. Processing…")

            base_time = timezone.now() + timedelta(minutes=1)
            lines = []

            for i, doc_url in enumerate(doc_urls):
                scheduled_time = base_time + timedelta(hours=i)
                try:
                    article = await process_google_doc(doc_url, scheduled_time)
                    if article:
                        url = f"https://cryptonic.news/article/{article.slug}"
                        lines.append(
                            f"⏱️ {scheduled_time.strftime('%H:%M')}\n{article.title}\n{url}"
                        )
                    else:
                        lines.append(f"❌ Failed to create article for:\n{doc_url}")
                except Exception as e:
                    self.stderr.write(f"[telegram] Error: {e}")
                    lines.append(f"❌ Error for:\n{doc_url}\n{e}")

            await event.reply("\n\n".join(lines))

        await client.start()
        self.stdout.write(self.style.SUCCESS("[telegram] ✅ Telegram listener started."))
        await client.run_until_disconnected()

    # ────────────────────────────────────────────────────────────────────
    # Scheduled publisher
    # ────────────────────────────────────────────────────────────────────
    async def publish_scheduled_once(self) -> int:
        """
        Publishes any Article with publish_at <= now and not yet published.
        Also pushes to Telegram & X if social_media_push is True.
        Returns number of published articles.
        """
        now = timezone.now()
        qs = Article.objects.filter(published=False, publish_at__lte=now).order_by("publish_at")
        articles = await sync_to_async(list)(qs)

        count = 0
        for article in articles:
            try:
                if article.social_media_push:
                    tags = await sync_to_async(lambda: [t.name for t in article.tags.all()])()
                    img_url = article.cover_image.url if article.cover_image else None

                    # Offload network I/O to a thread
                    await asyncio.to_thread(
                        telegrambot,
                        article.slug,
                        article.title,
                        article.preview_35,
                        img_url,
                        tags,
                    )

                    # small gap to avoid rate limits
                    await asyncio.sleep(15)

                    await asyncio.to_thread(
                        tweet_post,
                        article.slug,
                        article.title,
                        article.preview_35,
                        img_url,
                        tags,
                    )

                article.published = True
                await sync_to_async(article.save)()
                count += 1

                self.stdout.write(self.style.SUCCESS(
                    f"[publisher] ✅ Published: {article.title} (slug={article.slug})"
                ))
            except Exception as e:
                self.stderr.write(f"[publisher] ❌ Error publishing {article.id}: {e}")

        return count

    async def publisher_loop(self, every_seconds: int) -> None:
        self.stdout.write(f"[publisher] ⏳ Loop started (every {every_seconds}s).")
        while True:
            try:
                num = await self.publish_scheduled_once()
                if num:
                    self.stdout.write(f"[publisher] 📦 Published {num} article(s).")
            except Exception as e:
                self.stderr.write(f"[publisher] ⚠️ Loop error: {e}")
            await asyncio.sleep(every_seconds)

    # ────────────────────────────────────────────────────────────────────
    # Unpin expired
    # ────────────────────────────────────────────────────────────────────
    async def unpin_once(self) -> int:
        now = timezone.now()
        qs = Article.objects.filter(is_pinned=True, pinned_until__lte=now)
        items = await sync_to_async(list)(qs)

        for a in items:
            a.is_pinned = False
            a.pinned_until = None
            await sync_to_async(a.save)()
            self.stdout.write(f"[unpin] ✅ Unpinned: {a.title}")

        return len(items)

    async def unpin_loop(self, every_seconds: int) -> None:
        self.stdout.write(f"[unpin] ⏳ Loop started (every {every_seconds}s).")
        while True:
            try:
                num = await self.unpin_once()
                if num:
                    self.stdout.write(f"[unpin] 📦 Unpinned {num} article(s).")
            except Exception as e:
                self.stderr.write(f"[unpin] ⚠️ Loop error: {e}")
            await asyncio.sleep(every_seconds)

    # ────────────────────────────────────────────────────────────────────
    # Orchestrator
    # ────────────────────────────────────────────────────────────────────
    def handle(self, *args, **opts):
        pub_interval = int(opts["pub_interval"])
        unpin_interval = int(opts["unpin_interval"])

        async def main():
            tasks = []

            # Telegram listener (optional, only if env present)
            has_tg = all(os.getenv(k) for k in (
                "TELEGRAM_STRING_SESSION", "TELEGRAM_API_ID", "TELEGRAM_API_HASH"
            ))
            if has_tg:
                tasks.append(asyncio.create_task(self.telegram_task()))
            else:
                self.stdout.write(self.style.WARNING(
                    "[workers] Telegram creds missing — listener will be skipped."
                ))

            # Publisher + Unpin loops
            tasks.append(asyncio.create_task(self.publisher_loop(pub_interval)))
            tasks.append(asyncio.create_task(self.unpin_loop(unpin_interval)))

            self.stdout.write(self.style.SUCCESS("[workers] ✅ All loops started."))
            await asyncio.gather(*tasks)

        asyncio.run(main())
