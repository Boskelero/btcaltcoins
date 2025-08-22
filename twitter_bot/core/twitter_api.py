import os
import time
from io import BytesIO
from PIL import Image
import tweepy


def post_tweet(bot, text, image_bytes=None):
    # 1. Authenticate with Twitter API (OAuth 1.0a for media upload)
    auth = tweepy.OAuth1UserHandler(
        consumer_key=bot.consumer_key,
        consumer_secret=bot.consumer_secret,
        access_token=bot.access_token,
        access_token_secret=bot.access_token_secret,
    )
    api = tweepy.API(auth, wait_on_rate_limit=False)  # ⚠️ Disable auto-sleep

    # 2. Authenticate Tweepy v2 client (used for tweet posting)
    client = tweepy.Client(
        bearer_token=bot.bearer_token,
        consumer_key=bot.consumer_key,
        consumer_secret=bot.consumer_secret,
        access_token=bot.access_token,
        access_token_secret=bot.access_token_secret,
        wait_on_rate_limit=False,  # ⚠️ Disable auto-sleep
    )


    media_id = None

    try:
        # 4. Upload image if provided
        if image_bytes:
            img = Image.open(BytesIO(image_bytes))
            img = img.resize((500, 250))

            if img.mode == "RGBA":
                img = img.convert("RGB")

            temp_filename = "temp_tweet_img.jpg"
            img.save(temp_filename, format="JPEG")
            media_id = api.media_upload(filename=temp_filename).media_id_string
            os.remove(temp_filename)

        # 5. Post tweet using v2 client
        if media_id:
            tweet = client.create_tweet(text=text or "", media_ids=[media_id])
        else:
            tweet = client.create_tweet(text=text or "")

        tweet_id = tweet.data["id"]
        username = api.verify_credentials().screen_name
        tweet_url = f"https://twitter.com/{username}/status/{tweet_id}"
        return tweet_url

    except tweepy.TweepyException as e:
        if hasattr(e, "response") and e.response is not None:
            try:
                error_data = e.response.json()
                message = error_data.get("detail") or error_data.get("title") or str(e)
                raise Exception(f"❌ Twitter post failed: {message}")
            except Exception:
                raise Exception(f"❌ Twitter post failed: {str(e)}")
        else:
            raise Exception(f"❌ Twitter post failed: {str(e)}")

    except Exception as e:
        raise Exception(f"❌ Twitter post failed: {str(e)}")
