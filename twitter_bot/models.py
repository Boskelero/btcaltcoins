from django.db import models
from django.utils.text import slugify
from django.utils import timezone

class TwitterBot(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, blank=True)
    consumer_key = models.CharField(max_length=255, blank=True, null=True,)
    consumer_secret = models.CharField(max_length=255, blank=True, null=True,)
    access_token = models.CharField(max_length=255, blank=True, null=True,)
    access_token_secret = models.CharField(max_length=255, blank=True, null=True,)
    bearer_token = models.CharField(max_length=255, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    
    # 🔹 Description field
    description = models.TextField(blank=True, null=True, help_text="Optional description or notes about this bot.")

    # 🔹 Bot Role
    BOT_RANK_CHOICES = [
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
    bot = models.ForeignKey(
        "TwitterBot",
        on_delete=models.CASCADE,
        related_name="tweets"
    )
    text = models.TextField()
    tweet_url = models.URLField(blank=True)
    tweet_id = models.CharField(max_length=40, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    is_published = models.BooleanField(
        default=False,
        help_text="Whether this tweet has been successfully posted to Twitter."
    )
    scheduled_for = models.DateTimeField(
        null=True, blank=True, db_index=True,
        help_text="Optional date/time to schedule this tweet for automatic posting."
    )

    def is_scheduled(self):
        return self.scheduled_for and self.scheduled_for > timezone.now() and not self.is_published

    def __str__(self):
        status = "Scheduled" if self.is_scheduled() else "Published" if self.is_published else "Draft"
        return f"{status} Tweet by {self.bot.name} @ {self.created_at:%Y-%m-%d %H:%M}"

    class Meta:
        ordering = ["-created_at"]
