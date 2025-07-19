import re
import asyncio
import environ
from django.core.management.base import BaseCommand
from telethon import TelegramClient, events
from telethon.sessions import StringSession
from django.conf import settings
from asgiref.sync import sync_to_async
from django.utils import timezone
from articles.core.google_doc_processor import fetch_google_doc_data, save_article_from_google_doc

# Load env
env = environ.Env()
env.read_env(settings.BASE_DIR / ".env")

class Command(BaseCommand):
    help = "Start listening to the auto_publisher group for Google Docs links"

    def handle(self, *args, **kwargs):

        # Bot Cryptonic_minion
        string_session = env("TELEGRAM_STRING_SESSION")
        api_id = env.int("TELEGRAM_API_ID")
        api_hash = env("TELEGRAM_API_HASH")

        client = TelegramClient(
            session=StringSession(string_session),
            api_id=api_id,
            api_hash=api_hash
        )

        GOOGLE_DOCS_PATTERN = r'https://docs\.google\.com/document/d/[\w-]+'

        # Group name: Handle google docs
        group_id = -4909796015

        async def process_google_doc(url, publish_time):
            print(f"📡 Processing Google Doc: {url}")
            doc = fetch_google_doc_data(url)
            article = await sync_to_async(save_article_from_google_doc)(doc, publish_time=publish_time)
            return article

        async def main():
            await client.start()
            print("✅ Bot is now listening - Cryptonic_minion")


            @client.on(events.NewMessage(chats=group_id))
            async def handler(event):
                text = event.raw_text
                doc_urls = re.findall(GOOGLE_DOCS_PATTERN, text)

                if not doc_urls:
                    return

                await event.reply(f"📥 {len(doc_urls)} Google Doc(s) received. Processing...")

                base_time = timezone.now() + timezone.timedelta(minutes=1)

                response_lines = []
                for i, doc_url in enumerate(doc_urls):
                    scheduled_time = base_time + timezone.timedelta(hours=i)
                    try:
                        article = await process_google_doc(doc_url, scheduled_time)
                        article_url = f"https://cryptonic.news/article/{article.slug}"
                        response_lines.append(
                            f"⏱️:{scheduled_time.strftime('%H:%M')}\n{article.title}\n{article_url}"
                        )
                    except Exception as e:
                        print(f"❌ Error saving article: {e}")
                        response_lines.append(f"❌ Failed for:\n{e}\n {doc_url}")

                compiled_response = "\n\n".join(response_lines)
                await event.reply(compiled_response)

            await client.run_until_disconnected()

        loop = asyncio.get_event_loop()
        loop.run_until_complete(main())
