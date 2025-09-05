# image_generator/models.py
from django.db import models
from django.db.models import Q
from django.contrib.auth import get_user_model
from django.utils.text import slugify

User = get_user_model()

class ImageStyle(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)

    guide = models.TextField(
        help_text="Positive, prescriptive guidance. Prefixed to the user prompt."
    )

    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(
        default=False,
        help_text="If enabled and no style is chosen, use this style by default."
    )

    # Optional niceties
    order = models.PositiveIntegerField(default=0, help_text="UI ordering", blank=True)
    
    created_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="image_styles_created"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["order", "name"]
        indexes = [
            models.Index(fields=["is_active", "order"]),
            models.Index(fields=["slug"]),
        ]
        # Postgres: enforce a single default at the DB level
        constraints = [
            models.UniqueConstraint(
                condition=Q(is_default=True),
                fields=["is_default"],
                name="unique_default_style_when_true",
            )
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)[:140]
        # App-level guard too (nice for SQLite/dev)
        if self.is_default:
            ImageStyle.objects.exclude(pk=self.pk).update(is_default=False)
        super().save(*args, **kwargs)
