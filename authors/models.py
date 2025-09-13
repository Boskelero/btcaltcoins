from django.conf import settings
from django.db import models
from django.utils.text import slugify

class Author(models.Model):
    RANK_CHOICES = [
        ('freelancer', 'Freelancer'),
        ('external', 'Contributor'),
        ('internal', 'Staff Writer'),
        ('editor', 'Editor'),
    ]

    # Optional link to the user:
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,                 # ← optional in forms
        on_delete=models.SET_NULL,  # ← keep Author if the User is deleted
        related_name='author_profile',
    )

    profile_image = models.ImageField(upload_to='user-profile-images', null=True, blank=True)
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(unique=True)
    bio = models.TextField(max_length=500, blank=True)
    x = models.URLField("X Address", blank=True)
    telegram = models.URLField("Telegram Address", blank=True)
    linkedin = models.URLField("LinkedIn Address", blank=True)
    email = models.EmailField("Email Address", max_length=254, blank=True)
    rank = models.CharField(max_length=20, choices=RANK_CHOICES, default='freelancer')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        # name is unique & required, so this will usually be used
        return self.name or (self.user and self.user.get_username()) or "Author"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    # helpers
    def is_internal(self):
        return self.rank in ['internal', 'editor']

    def is_editor(self):
        return self.rank == 'editor'

    def can_access_dashboard(self):
        return self.rank in ['external', 'internal', 'editor']
