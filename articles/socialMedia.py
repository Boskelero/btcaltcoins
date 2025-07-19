import os
import tweepy
import requests
from PIL import Image
from io import BytesIO
from django.conf import settings


token = settings.TELEGRAM_BOT_TOKEN

def telegrambot(article_slug, article_title, article_preview_35, article_cover_image, article_tags):


    chat_id = "@CryptonicNewsChannel"

    article_url = f"https://www.cryptonic.co/article/{article_slug}/?utm_source=telegram&utm_medium=social&utm_campaign=telegram_post"
    tags_str = " ".join(f"#{tag.replace(' ', '')}" for tag in article_tags)

    caption = (
        f"<b>{article_title}</b>\n\n"
        # f"{article_preview_35}\n\n"
        f"{' '.join(article_preview_35.split()[:25])}...\n\n"
        f"<a href='{article_url}'>Read more</a>\n\n"
        f"{tags_str}"
    )

    img_uri = article_cover_image or "https://storage.googleapis.com/cryptonic-static-files-dev/images/logo/if-no-image-this-is-base.png"

    try:
        res = requests.get(img_uri)
        res.raise_for_status()
        img = Image.open(BytesIO(res.content)).convert("RGB").resize((500, 250))
        buf = BytesIO()
        img.save(buf, format="JPEG")
        buf.seek(0)

        telegram_url = f"https://api.telegram.org/bot{token}/sendPhoto"
        files = {"photo": buf}
        data = {"chat_id": chat_id, "caption": caption, "parse_mode": "HTML"}

        response = requests.post(telegram_url, files=files, data=data)
        response.raise_for_status()

        msg_id = response.json()["result"]["message_id"]
        post_url = f"https://t.me/{chat_id[1:]}/{msg_id}"
        print("✅ Telegram message sent:", post_url)
        return post_url

    except Exception as e:
        print("❌ Telegram error:", e)
        return None







# Tweet out the article.
def tweet_post(article_slug, article_title, article_cover_image, article_tags):
    print('Tweeting out the article.')
    import tempfile

    # Auth setup
    auth = tweepy.OAuthHandler(settings.TWITTER_API_KEY, settings.TWITTER_API_KEY_SECRET)
    auth.set_access_token(settings.TWITTER_ACCESS_TOKEN, settings.TWITTER_ACCESS_TOKEN_SECRET)
    api = tweepy.API(auth, wait_on_rate_limit=True)

    try:

        img_uri = article_cover_image or "https://storage.googleapis.com/cryptonic-static-files-dev/images/logo/if-no-image-this-is-base.png"

        # Download image
        response = requests.get(img_uri)
        response.raise_for_status()

        img = Image.open(BytesIO(response.content)).resize((500, 250))
        if img.mode in ('RGBA', 'P', 'LA'):
            img = img.convert('RGB')

        # Save to temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tmp_file:
            img.save(tmp_file, format='JPEG')
            tmp_file_path = tmp_file.name

        # Upload media and tweet
        media_id = api.media_upload(filename=tmp_file_path).media_id_string
        tags_str = ', '.join([f"#{tag.replace(' ', '')}" for tag in article_tags])
        text = f"{article_title}\n\nRead more: https://www.cryptonic.co/article/{article_slug}/?utm_source=twitter&utm_medium=social&utm_campaign=twitter_post\n\n{tags_str}"

        api.update_status(status=text, media_ids=[media_id])
        print("✅ Tweeted!")

        os.remove(tmp_file_path)

    except Exception as e:
        print(f"❌ Tweet error: {e}")
