# prompts/models.py
from django.conf import settings
from django.db import models

class PromptTemplate(models.Model):
    APP_CHOICES = [
        ("chatgpt", "ChatGPT"),
        ("twitter", "Twitter"),
        ("telegram", "Telegram"),
        ("image", "Image"),
    ]

    app = models.CharField(max_length=24, choices=APP_CHOICES, db_index=True, default="chatgpt")
    category = models.SlugField(max_length=48, db_index=True)  # keep your current values
    key = models.SlugField(max_length=80, blank=True, null=True)  # TEMPORARY nullable for backfill

    name = models.CharField(max_length=120)  # no unique=True for flexibility
    system_preamble = models.TextField(blank=True)
    template_text = models.TextField()
    variables = models.JSONField(default=dict, blank=True)

    model_hint = models.CharField(max_length=64, blank=True)
    temperature = models.FloatField(default=0.8)
    max_tokens = models.PositiveIntegerField(default=1200)

    version = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True, db_index=True)

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # defer unique_together until after backfill
        indexes = [
            models.Index(fields=["app", "category", "is_active"]),
            models.Index(fields=["app", "key", "is_active"]),
        ]
        ordering = ["app", "category", "-updated_at"]

    def __str__(self):
        return f"{self.app}:{self.category}:{self.key or 'no-key'} – {self.name}"
