# prompts/models.py
from django.conf import settings
from django.db import models

class PromptTemplate(models.Model):
    CATEGORY_CHOICES = [
        ("base", "Base rules"),
        ("editorial", "Editorial"),
        ("press_release", "Press release"),
        ("news", "News"),
        ("rewrite", "Rewrite"),
        ("image", "Image"),
        ("twitter", "Twitter"),
        ("sitemap", "Sitemap"),
        ("extra_source_url", "Extra source URL"),
        ("generic", "Generic"),
    ]

    name = models.CharField(max_length=120, unique=True)  # human label
    category = models.CharField(max_length=32, choices=CATEGORY_CHOICES, default="generic")
    description = models.TextField(blank=True)
    template_text = models.TextField(help_text="Rules + layout instructions.")
    is_active = models.BooleanField(default=True, db_index=True)

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["category", "is_active"]),
        ]
        ordering = ["category", "-updated_at"]  # newest first within category

    def __str__(self):
        return f"{self.name} [{self.category}]"
