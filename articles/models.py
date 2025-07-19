# ── Standard Library ─────────────────────────────────────────────
import os
import re
import uuid
from pathlib import Path
from django.utils import timezone

# ── Third-party Packages ─────────────────────────────────────────
from django_ckeditor_5.fields import CKEditor5Field
from taggit.managers import TaggableManager

# ── Django Core ─────────────────────────────────────────────────
from django.db import models
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils.html import strip_tags
from django.utils.text import slugify

User = get_user_model()  # ✅ Now used consistently below


class Item(models.Model):
    name = models.CharField(max_length=200)
    created = models.DateTimeField(auto_now_add=True)


class Author(models.Model):
    user = models.OneToOneField(User, null=True, on_delete=models.CASCADE)
    profile_image = models.ImageField(upload_to='user-profile-images', null=True, blank=True)
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(unique=True)
    bio = models.TextField(max_length=500, blank=True)
    x = models.URLField("X Address", blank=True)
    telegram = models.URLField("Telegram Address", blank=True)
    linkedin = models.URLField("LinkedIn Address", blank=True)
    email = models.EmailField("Email Address", max_length=254, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.user)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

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
    

class Article(models.Model):
    slug = models.SlugField(max_length=200, unique=True)
    meta_title = models.CharField(max_length=500, blank=True)
    meta_description = models.TextField(max_length=500, blank=True)
    title = models.CharField(max_length=200)
    content = CKEditor5Field(blank=True, null=True, config_name='extends')
    cover_image = models.ImageField(upload_to=upload_to_unique_cover, blank=True, max_length=500)
    image_source_name = models.CharField(max_length=500, blank=True, help_text="Example: DepositPhoto.")
    image_url_source = models.CharField(max_length=500, blank=True, help_text="Enter the URL of the image source.")
    publish_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    categories = models.ManyToManyField(Category, through='ArticleCategory', blank=True)
    social_media_push = models.BooleanField(default=False)
    author = models.ForeignKey(Author, on_delete=models.SET_NULL, null=True, blank=True)
    disclaimer = models.ForeignKey(Disclaimer, on_delete=models.SET_NULL, null=True, blank=True)
    published = models.BooleanField(default=False)
    tags = TaggableManager(blank=True)
    visit_count = models.PositiveIntegerField(default=0)
    # ✅ Feature Fields
    is_featured = models.BooleanField(default=False)
    google_doc_id = models.CharField(max_length=100, blank=True, null=True, unique=True)
    # ✅ Pinning Fields
    is_pinned = models.BooleanField(default=False)
    pinned_until = models.DateTimeField(null=True, blank=True)
    preview_token = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, null=True, blank=True)
    
    @property
    def is_actively_pinned(self):
        return self.is_pinned and (not self.pinned_until or self.pinned_until > timezone.now())

    def __str__(self):
        return f"{self.author} | {self.title}"

    def delete(self, *args, **kwargs):
        if self.cover_image:
            self.cover_image.delete(save=False)
        super().delete(*args, **kwargs)

    # Using this on Intro Section on Article number 2
    @property
    def preview_35(self):
        return self.get_preview(35)

    # Using this at More News Section
    def get_preview(self, word_limit=25):
        if not self.content:
            return ""
        plain_text = strip_tags(self.content)
        words = re.split(r'\s+', plain_text.strip())
        preview = ' '.join(words[:word_limit])
        return f"{preview}..." if len(words) > word_limit else preview

    def save(self, *args, **kwargs):
        try:
            this = Article.objects.get(pk=self.pk)
            if this.cover_image != self.cover_image:
                this.cover_image.delete(save=False)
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




