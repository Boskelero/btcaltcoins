from django.db import models
from django.utils.text import slugify

class TwitterBot(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, blank=True)
    prompt = models.TextField(help_text="The default prompt or tweet pattern this bot will use.")
    consumer_key = models.CharField(max_length=255)
    consumer_secret = models.CharField(max_length=255)
    access_token = models.CharField(max_length=255)
    access_token_secret = models.CharField(max_length=255)
    bearer_token = models.CharField(max_length=255, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    
    # 🔹 Description field
    description = models.TextField(blank=True, null=True, help_text="Optional description or notes about this bot.")

    # 🔹 Bot Role
    BOT_RANK_CHOICES = [
        ("guru", "Guru"),
        ("moderator", "Moderator"),
        ("normal", "Normal"),
        ("shiller", "Shiller"),
    ]
    bot_rank = models.CharField(max_length=20, choices=BOT_RANK_CHOICES, default="normal")

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while TwitterBot.objects.exclude(pk=self.pk).filter(slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name
    
    def latest_tweet(self):
        return self.tweets.order_by("-created_at").first()




class Tweet(models.Model):
    bot = models.ForeignKey(TwitterBot, on_delete=models.CASCADE, related_name="tweets")
    text = models.TextField()
    tweet_url = models.URLField()
    tweet_id = models.CharField(max_length=40, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Tweet by {self.bot.name} @ {self.created_at:%Y-%m-%d %H:%M}"

    

