from django.db import models
from django.contrib.auth import get_user_model
from django.utils.text import slugify
from django.utils import timezone
from django.urls import reverse
from django.core.exceptions import ValidationError


from django_ckeditor_5.fields import CKEditor5Field
from .storage import HelpDeskVideoStorage

helpdesk_video_storage = HelpDeskVideoStorage()


User = get_user_model()

# ───────── optional: centralised upload path (keeps filenames tidy) ─────────
def help_video_upload_to(instance, filename: str) -> str:
    # You already have `location = "help-desk-videos"` on the storage.
    # This function is mainly to improve organization under that prefix.
    # Example output: help-desk-videos/topic-slug/article-slug/filename.mp4
    topic_slug = (instance.topic.slug if instance.topic else "general")
    article_slug = (instance.slug or "draft")
    return f"{topic_slug}/{article_slug}/{filename}"

# ───────── optional validation helpers ─────────
ALLOWED_VIDEO_EXTS = ["mp4", "webm", "ogg", "mov", "m4v"]
MAX_VIDEO_SIZE_MB = 512  # adjust to taste

def validate_video_size(file):
    if file.size > MAX_VIDEO_SIZE_MB * 1024 * 1024:
        raise ValidationError(f"Video file exceeds {MAX_VIDEO_SIZE_MB} MB.")

class HelpTopic(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class HelpArticle(models.Model):
    topic = models.ForeignKey(
        HelpTopic, on_delete=models.SET_NULL, null=True, blank=True, related_name="articles"
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)

    summary = models.CharField(max_length=300, blank=True)
    body = CKEditor5Field("Body", config_name="extends", blank=True)

    # ► Store the video file in your GCS bucket under 'help-desk-videos'
    video = models.FileField(
        storage=helpdesk_video_storage,
        upload_to="%Y/%m/",
        blank=True,
        null=True,
    )

    is_published = models.BooleanField(default=True)

    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["topic__order", "order", "-created_at"]
        indexes = [
            models.Index(fields=["slug"]),
            models.Index(fields=["is_published", "created_at"]),
            models.Index(fields=["title"]),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        # ensure slug before first save, used by upload_to path
        if not self.slug:
            base = slugify(self.title)[:200]
            candidate = base
            i = 1
            while HelpArticle.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
                i += 1
                candidate = f"{base}-{i}"
            self.slug = candidate
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("help_desk:article_detail", kwargs={"slug": self.slug})

    @property
    def has_video(self) -> bool:
        return bool(self.video)

    @property
    def video_url(self) -> str:
        """Convenience accessor for templates."""
        return self.video.url if self.video else ""
