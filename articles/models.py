# ── Standard Library ─────────────────────────────────────────────
import os
import re
import uuid
from django.utils import timezone

# ── Third-party Packages ─────────────────────────────────────────
from django_ckeditor_5.fields import CKEditor5Field
from taggit.managers import TaggableManager

# ── Django Core ─────────────────────────────────────────────────
from django.db import models
from django.contrib.auth import get_user_model
from django.utils.html import strip_tags
from django.utils.text import slugify
from authors.models import Author
from django.urls import reverse


User = get_user_model() 


class Category(models.Model):
    slug = models.SlugField(max_length=120, unique=True)
    name = models.CharField(max_length=120, unique=True)
    category_image = models.ImageField(upload_to='category-images', null=True, blank=True)
    content = CKEditor5Field(blank=True, null=True, config_name='extends')
    meta_title = models.CharField(max_length=500, blank=True)
    meta_description = models.TextField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, blank=True, null=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name).lower()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


def upload_to_unique_cover(instance, filename):
    ext = filename.split('.')[-1]
    filename = f"{uuid.uuid4()}.{ext}"
    return os.path.join('cover-images/user', filename)


class Disclaimer(models.Model):
    label = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.label
    

# articles/models.py
from django.db import models
from django.utils import timezone
from django.urls import reverse
from django.utils.html import strip_tags
from taggit.managers import TaggableManager
import re, uuid

class Article(models.Model):
    slug = models.SlugField(max_length=200, unique=True)
    meta_title = models.CharField(max_length=500, blank=True)
    meta_description = models.TextField(max_length=500, blank=True)
    title = models.CharField(max_length=200)
    content = CKEditor5Field(blank=True, null=True, config_name='extends')
    keywords = models.CharField(max_length=500, blank=True, help_text="Comma-separated SEO keywords")
    cover_image = models.ImageField(upload_to=upload_to_unique_cover, blank=True, max_length=500)
    image_source_name = models.CharField(max_length=500, blank=True, help_text="Example: DepositPhoto.")
    image_url_source = models.CharField(max_length=500, blank=True, help_text="Enter the URL of the image source.")
    publish_at = models.DateTimeField(db_index=True)  # schedule time
    published = models.BooleanField(default=False, db_index=True)  # currently live?
    published_at = models.DateTimeField(null=True, blank=True, db_index=True)  # actual go-live time ✅
    updated_at = models.DateTimeField(auto_now=True)  # last change time ✅

    created_at = models.DateTimeField(auto_now_add=True)
    categories = models.ManyToManyField(Category, through='ArticleCategory', blank=True)
    social_media_push = models.BooleanField(default=False)

    author = models.ForeignKey(Author, on_delete=models.SET_NULL, null=True, blank=True)
    disclaimer = models.ForeignKey(Disclaimer, on_delete=models.SET_NULL, null=True, blank=True)
    tags = TaggableManager(blank=True)
    visit_count = models.PositiveIntegerField(default=0)
    is_featured = models.BooleanField(default=False)
    google_doc_id = models.CharField(max_length=100, blank=True, null=True, unique=True)
    is_pinned = models.BooleanField(default=False)
    pinned_until = models.DateTimeField(null=True, blank=True)
    preview_token = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, null=True, blank=True)
    google_index = models.BooleanField(default=True, help_text="Uncheck to prevent Google from indexing this article.")
    ai_generated = models.BooleanField(default=False, db_index=True)

    class Meta:
        ordering = ("-publish_at", "-id")

    @property
    def status(self) -> str:
        if self.published:
            return "published"
        if self.publish_at and self.publish_at > timezone.now():
            return "scheduled"
        return "draft"
    
    @property
    def is_actively_pinned(self):
        return self.is_pinned and (not self.pinned_until or self.pinned_until > timezone.now())

    def __str__(self):
        return f"{self.author} | {self.title}"

    def delete(self, *args, **kwargs):
        if self.cover_image:
            self.cover_image.delete(save=False)
        super().delete(*args, **kwargs)

    @property
    def preview_35(self):
        return self.get_preview(35)

    def get_preview(self, word_limit=25):
        if not self.content:
            return ""
        plain_text = strip_tags(self.content)
        words = re.split(r'\s+', plain_text.strip())
        preview = ' '.join(words[:word_limit])
        return f"{preview}..." if len(words) > word_limit else preview

    def get_absolute_url(self):
        return reverse("articles:article_page", kwargs={"slug": self.slug})
    
    def save(self, *args, **kwargs):
        try:
            prev = Article.objects.get(pk=self.pk)
            if prev.cover_image and prev.cover_image != self.cover_image:
                prev.cover_image.delete(save=False)
        except Article.DoesNotExist:
            pass
        super().save(*args, **kwargs)


class ArticleCategory(models.Model):
    article = models.ForeignKey(Article, on_delete=models.CASCADE)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    order = models.IntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.article.title} - {self.category.name}"


class Subscriber(models.Model):
    email_address = models.EmailField("Email Address", max_length=254, unique=True)


