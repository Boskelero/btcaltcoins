from django.db import models


class TelegramBot(models.Model):
    """Represents a Telegram bot that can be assigned to clients."""

    # 🔹 Basic Info
    name = models.CharField(max_length=255, unique=True)
    tg_username = models.CharField(max_length=100, unique=True, help_text="e.g., @botname")
    image = models.ImageField(upload_to="bot_images/", blank=True, null=True)

    # 🔹 API Credentials
    api_id = models.CharField(max_length=50, blank=True, null=True)
    api_hash = models.CharField(max_length=100, blank=True, null=True)

    # 🔹 String Session (instead of file)
    string_session = models.TextField(blank=True, null=True, help_text="string session")

    # 🔹 Description field
    description = models.TextField(blank=True, null=True, help_text="Optional description or notes about this bot.")

    # 🔹 Bot Role
    BOT_RANK_CHOICES = [
        ("moderator", "Moderator"),
        ("normal", "Normal"),
        ("shiller", "Shiller"),
        ("bot-helper", "Bot-helper"),
    ]
    bot_rank = models.CharField(max_length=20, choices=BOT_RANK_CHOICES, default="normal")

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} (@{self.tg_username})"

