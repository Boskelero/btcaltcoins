from datetime import timedelta
from math import ceil

from django.db import models
from django.db.models import F, Q
from django.utils import timezone
from django.core.exceptions import ValidationError


class Banner(models.Model):
    class Position(models.TextChoices):
        STICKY_TOP = "sticky_top", "Sticky Top"
        STICKY_BOTTOM = "sticky_bottom", "Sticky Bottom"
        SIDEBAR = "sidebar", "Sidebar"
        FEATURE = "feature", "Leaderboard"

    class CreativeType(models.TextChoices):
        IMAGE = "image", "Image / GIF"
        HTML  = "html",  "Raw HTML / JS"
        VIDEO = "video", "MP4 Video"

    # What & Where
    name = models.CharField(max_length=150)
    position = models.CharField(max_length=32, choices=Position.choices)
    creative_type = models.CharField(max_length=10, choices=CreativeType.choices)

    # IMAGE
    image_desktop = models.ImageField(upload_to="banners/", blank=True, null=True)
    image_mobile  = models.ImageField(upload_to="banners/", blank=True, null=True)
    image_alt     = models.CharField(max_length=200, blank=True)

    # HTML
    html_desktop = models.TextField(blank=True)
    html_mobile  = models.TextField(blank=True)

    # VIDEO
    video_desktop = models.FileField(upload_to="banners/", blank=True, null=True)
    video_mobile  = models.FileField(upload_to="banners/", blank=True, null=True)
    video_poster  = models.ImageField(upload_to="banners/", blank=True, null=True)
    video_autoplay = models.BooleanField(default=True)
    video_muted    = models.BooleanField(default=True)
    video_loop     = models.BooleanField(default=True)
    video_controls = models.BooleanField(default=False)

    # Click-through
    link_url = models.URLField(blank=True)

    # Scheduling
    active    = models.BooleanField(default=True)
    starts_at = models.DateTimeField(blank=True, null=True)
    ends_at   = models.DateTimeField(blank=True, null=True)
    duration_days = models.PositiveIntegerField(
        blank=True, null=True,
        help_text=(
            "If Ends is empty, it will be set from Starts + Duration. "
            "If Ends is provided, Duration will be computed from Starts/Ends."
        ),
    )

    # Metrics
    impressions = models.PositiveIntegerField(default=0, editable=False)
    impressions_today = models.PositiveIntegerField(default=0, editable=False)
    last_impressions_reset = models.DateField(blank=True, null=True)
    clicks = models.PositiveIntegerField(default=0, editable=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["position", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["position"],
                condition=Q(active=True),
                name="unique_active_banner_per_position",
            )
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.position})"

    # ───────── Validation ─────────
    def clean(self):
        if self.creative_type == self.CreativeType.IMAGE and not (self.image_desktop or self.image_mobile):
            raise ValidationError("Provide at least one image (desktop or mobile).")
        if self.creative_type == self.CreativeType.HTML and not (self.html_desktop or self.html_mobile):
            raise ValidationError("Provide HTML/JS (desktop or mobile).")
        if self.creative_type == self.CreativeType.VIDEO and not (self.video_desktop or self.video_mobile):
            raise ValidationError("Provide an MP4 video (desktop or mobile).")
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            raise ValidationError("Ends at must be after Starts at.")

    # ───────── Derived value ─────────
    @property
    def total_days(self):
        """
        Number of days between starts_at and ends_at (ceil; min=1).
        Returns None if either date is missing.
        """
        if self.starts_at and self.ends_at:
            seconds = (self.ends_at - self.starts_at).total_seconds()
            # treat any partial day as a full day
            return max(1, int(ceil(seconds / 86400.0)))
        return None

    # ───────── Status & counters ─────────
    def is_live(self, now=None):
        now = now or timezone.now()
        if not self.active:
            return False
        if self.starts_at and now < self.starts_at:
            return False
        if self.ends_at and now >= self.ends_at:
            return False
        if self.last_impressions_reset != now.date():
            self.impressions_today = 0
            self.last_impressions_reset = now.date()
            self.save(update_fields=["impressions_today", "last_impressions_reset"])
        return True

    def bump_impression(self):
        type(self).objects.filter(pk=self.pk).update(
            impressions=F("impressions") + 1,
            impressions_today=F("impressions_today") + 1,
        )

    def bump_click(self):
        type(self).objects.filter(pk=self.pk).update(clicks=F("clicks") + 1)

    # ───────── Consistency rules ─────────
    def save(self, *args, **kwargs):
        """
        Keep schedule fields consistent:
          • If Starts + Ends present → compute Duration from the dates.
          • Else if Starts + Duration present → compute Ends.
          • If neither combination is present, leave as is.
        """
        if self.starts_at and self.ends_at:
            td = self.total_days
            if td is not None:
                self.duration_days = td
        elif self.starts_at and self.duration_days and not self.ends_at:
            self.ends_at = self.starts_at + timedelta(days=int(self.duration_days))

        super().save(*args, **kwargs)
