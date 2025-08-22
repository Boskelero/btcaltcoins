# prompts/models.py
from django.conf import settings
from django.db import models
from django.utils.text import slugify


class PromptTemplate(models.Model):
    class App(models.TextChoices):
        CHATGPT = "chatgpt", "ChatGPT"
        TWITTER = "twitter", "Twitter"
        TELEGRAM = "telegram", "Telegram"
        IMAGE   = "image",   "Image"

    class Category(models.TextChoices):
        BASE          = "base",          "Base"
        EDITORIAL     = "editorial",     "Editorial"
        REWRITE       = "rewrite",       "Rewrite"
        PRESS_RELEASE = "press_release", "Press release"
        IMAGE_DESIGN  = "image_design",  "Image design"
        EXTRA         = "extra",         "Extra"
        OTHER         = "other",         "Other"

    app = models.CharField(
        max_length=24, choices=App.choices, db_index=True, default=App.CHATGPT
    )
    category = models.CharField(
        max_length=32, choices=Category.choices, db_index=True, default=Category.BASE
    )

    # Use slug as the stable identifier (required + indexed).
    slug = models.SlugField(max_length=80, db_index=True)

    name = models.CharField(max_length=120)
    system_preamble = models.TextField(blank=True)
    template_text = models.TextField()
    variables = models.JSONField(default=dict, blank=True)

    model_hint = models.CharField(max_length=64, blank=True)
    temperature = models.FloatField(default=0.8)
    max_tokens = models.PositiveIntegerField(default=1200)

    version = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True, db_index=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["app", "category", "is_active"]),
            models.Index(fields=["slug"]),
        ]
        constraints = [
            # one slug per (app, category)
            models.UniqueConstraint(
                fields=["app", "category", "slug"],
                name="uniq_prompt_slug_in_app_category",
            )
        ]
        ordering = ["app", "category", "-updated_at"]

    def __str__(self):
        return f"{self.app}:{self.category}:{self.slug} – {self.name}"

    def save(self, *args, **kwargs):
        # Auto-fill slug from name if empty
        if not self.slug:
            base = slugify(self.name)[:80] or "prompt"
            slug = base
            i = 2
            # ensure uniqueness within (app, category)
            while PromptTemplate.objects.exclude(pk=self.pk).filter(
                app=self.app, category=self.category, slug=slug
            ).exists():
                suffix = f"-{i}"
                slug = f"{base[:80-len(suffix)]}{suffix}"
                i += 1
            self.slug = slug
        super().save(*args, **kwargs)
