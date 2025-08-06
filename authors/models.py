from django.db import models
from django.contrib.auth import get_user_model
from django.utils.text import slugify

User = get_user_model()

class Author(models.Model):
    RANK_CHOICES = [
        ('freelancer', 'Freelancer'),       # Ad-hoc or limited access
        ('external', 'Contributor'),        # Trusted external partner
        ('internal', 'Staff Writer'),       # In-house writer
        ('editor', 'Editor'),               # Full access
    ]

    user = models.OneToOneField(User, null=True, on_delete=models.CASCADE)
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
        return str(self.name or self.user)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    # Access helpers
    def is_internal(self):
        return self.rank in ['internal', 'editor']

    def is_editor(self):
        return self.rank == 'editor'

    def can_access_dashboard(self):
        return self.rank in ['internal', 'editor', 'external']
