import os
import tweepy
import requests
from PIL import Image
from io import BytesIO
from django.conf import settings



token = settings.TELEGRAM_BOT_TOKEN

def telegrambot(article_slug, article_title, article_preview_35, article_cover_image, article_tags):
    print('Telegram bot is activated....')
    print('token: \n', token)


    chat_id = "@CryptonicNewsChannel"

    article_url = f"https://www.cryptonic.co/article/{article_slug}/?utm_source=telegram&utm_medium=social&utm_campaign=telegram_post"
    tags_str = " ".join(f"#{tag.replace(' ', '')}" for tag in article_tags)

    caption = (
        f"<b>{article_title}</b>\n\n"
        f"{' '.join(article_preview_35.split()[:25])}...\n\n"
        f"<a href='{article_url}'>Read more</a>\n\n"
    )
    if article_tags:
        tags_str = " ".join(f"#{tag.replace(' ', '')}" for tag in article_tags)
        caption += f"{tags_str}"

    img_uri = article_cover_image or "https://storage.googleapis.com/cryptonic-static-dev/images/logo/if-no-image-this-is-base.png"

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

import tempfile





def tweet_post(article_slug, article_title, article_preview_35, article_cover_image, article_tags):
    print('Tweeting out the article...')

    try:
        # Use default image if none provided
        img_uri = article_cover_image or "https://storage.googleapis.com/cryptonic-static-dev/images/logo/if-no-image-this-is-base.png"

        # Download and resize image
        response = requests.get(img_uri)
        response.raise_for_status()
        img = Image.open(BytesIO(response.content)).resize((500, 250))
        if img.mode in ('RGBA', 'P', 'LA'):
            img = img.convert('RGB')

        # Save to temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp_file:
            img.save(tmp_file, format="JPEG")
            tmp_file_path = tmp_file.name

        # Auth v1.1 for media upload
        auth_v1 = tweepy.OAuth1UserHandler(
            consumer_key=settings.TWITTER_API_KEY,
            consumer_secret=settings.TWITTER_API_KEY_SECRET,
            access_token=settings.TWITTER_ACCESS_TOKEN,
            access_token_secret=settings.TWITTER_ACCESS_TOKEN_SECRET,
        )
        api_v1 = tweepy.API(auth_v1)
        media_id = api_v1.media_upload(filename=tmp_file_path).media_id_string

        # Auth v2 for tweet posting
        client = tweepy.Client(
            bearer_token=settings.TWITTER_BEARER_TOKEN,
            consumer_key=settings.TWITTER_API_KEY,
            consumer_secret=settings.TWITTER_API_KEY_SECRET,
            access_token=settings.TWITTER_ACCESS_TOKEN,
            access_token_secret=settings.TWITTER_ACCESS_TOKEN_SECRET,
        )

        # Build tweet text
        tags_str = " ".join([f"#{tag.replace(' ', '')}" for tag in article_tags])
        short_preview = " ".join(article_preview_35.split()[:12]) + "..."
        tweet_text = (
            f"{article_title}\n\n"
            f"{short_preview}\n\n"
            f"{tags_str}\n\n"
            f"https://www.cryptonic.co/article/{article_slug}/?utm_source=twitter&utm_medium=social&utm_campaign=twitter_post"
        )

        client.create_tweet(text=tweet_text)  # No media_ids — just text and link
        # Post the tweet
        response = client.create_tweet(text=tweet_text, media_ids=[media_id])
        tweet_id = response.data["id"]

        # Build tweet URL
        username = api_v1.verify_credentials().screen_name
        tweet_url = f"https://twitter.com/{username}/status/{tweet_id}"
        print("✅ Tweeted:", tweet_url)

        os.remove(tmp_file_path)
        return tweet_url

    except Exception as e:
        print("❌ Tweet error:", e)
        return None
