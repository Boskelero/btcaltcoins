# telegram_bot/models.py
from django.db import models
from django.utils.text import slugify

class TelegramBot(models.Model):
    class Rank(models.TextChoices):
        MODERATOR = "moderator", "Moderator"
        NORMAL    = "normal",    "Normal"
        SHILLER   = "shiller",   "Shiller"
        HELPER    = "bot-helper","Bot helper"

    # Identity
    name        = models.CharField(max_length=255, unique=True)
    slug        = models.SlugField(max_length=80, unique=True, blank=True, null=True)  # <-- null=True

    tg_username = models.CharField(
        max_length=100,
        unique=True,
        help_text="Bot or user handle (without @)."
    )
    image       = models.ImageField(upload_to="bot_images/", blank=True, null=True)
    description = models.TextField(blank=True, null=True)

    # Auth
    bot_token      = models.CharField(max_length=255, blank=True, null=True, help_text="Bot API token (optional).")
    api_id         = models.CharField(max_length=50,  blank=True, null=True, help_text="Telethon: API ID")
    api_hash       = models.CharField(max_length=100, blank=True, null=True, help_text="Telethon: API hash")
    string_session = models.TextField(blank=True, null=True, help_text="Telethon: string session")

    # Meta
    bot_rank   = models.CharField(max_length=20, choices=Rank.choices, default=Rank.NORMAL)
    is_active  = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["tg_username"]),
            models.Index(fields=["is_active"]),
        ]
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} (@{self.tg_username})"

    def save(self, *args, **kwargs):
        if self.tg_username:
            self.tg_username = self.tg_username.lstrip("@").strip()

        # normalize empty slug to None so UNIQUE doesn't collide on ""
        if self.slug == "":
            self.slug = None

        if not self.slug:
            base = slugify(self.name) or "bot"
            slug = base
            i = 1
            qs = TelegramBot.objects.exclude(pk=self.pk)
            while qs.filter(slug=slug).exists():
                i += 1
                slug = f"{base}-{i}"
            self.slug = slug

        super().save(*args, **kwargs)

    @property
    def uses_bot_api(self) -> bool:
        return bool(self.bot_token)

    @property
    def display_username(self) -> str:
        return f"@{self.tg_username}" if self.tg_username else ""

    def latest_message(self):
        return self.messages.order_by("-sent_at", "-created_at").first()


class TelegramMessage(models.Model):
    class Status(models.TextChoices):
        QUEUED   = "queued",   "Queued"
        SENT     = "sent",     "Sent"
        FAILED   = "failed",   "Failed"
        DELETED  = "deleted",  "Deleted"

    class MediaType(models.TextChoices):
        TEXT     = "text",     "Text"
        PHOTO    = "photo",    "Photo"
        VIDEO    = "video",    "Video"
        DOCUMENT = "document", "Document"
        OTHER    = "other",    "Other"

    bot = models.ForeignKey(TelegramBot, on_delete=models.CASCADE, related_name="messages")

    chat_id       = models.CharField(max_length=100, help_text="Numeric chat id or @channel/username")
    message_id    = models.BigIntegerField(blank=True, null=True, db_index=True,
                                           help_text="ID returned by Telegram after sending")
    text          = models.TextField(blank=True)
    media_type    = models.CharField(max_length=12, choices=MediaType.choices, default=MediaType.TEXT)
    media_file_id = models.CharField(max_length=255, blank=True, null=True,
                                     help_text="Telegram file_id for reusing uploaded media")

    status       = models.CharField(max_length=12, choices=Status.choices, default=Status.SENT, db_index=True)
    error        = models.TextField(blank=True, null=True)
    scheduled_at = models.DateTimeField(blank=True, null=True)
    sent_at      = models.DateTimeField(blank=True, null=True)
    created_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["bot", "chat_id"]),
            models.Index(fields=["status", "-sent_at"]),
            models.Index(fields=["-created_at"]),
        ]
        ordering = ["-sent_at", "-created_at"]

    def __str__(self):
        t = (self.text or "").strip().replace("\n", " ")
        return f"{self.bot.name} → {self.chat_id}: {t[:60]}{'…' if len(t) > 60 else ''}"
