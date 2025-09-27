from django.conf import settings
from django.db import models
from django.utils.text import slugify

def unique_slugify(instance, value, slug_field_name="slug", allow_unicode=False):
    """
    Make a slug from `value` and ensure it is unique for the model by adding -2, -3, ...
    """
    base_slug = slugify(value, allow_unicode=allow_unicode)
    if not base_slug:
        base_slug = "author"  # fallback

    slug_field = instance._meta.get_field(slug_field_name)
    max_length = getattr(slug_field, "max_length", 50) or 50

    # Trim to max_length
    base_slug = base_slug[:max_length].rstrip("-")

    slug = base_slug
    Model = instance.__class__
    suffix = 2

    # Exclude current instance when updating
    def slug_exists(s):
        return (
            Model._default_manager
            .filter(**{slug_field_name: s})
            .exclude(pk=instance.pk)
            .exists()
        )

    while slug_exists(slug):
        tail = f"-{suffix}"
        slug = (base_slug[: max_length - len(tail)].rstrip("-")) + tail
        suffix += 1

    return slug


class Author(models.Model):
    RANK_CHOICES = [
        ("freelancer", "Freelancer"),
        ("external", "Contributor"),
        ("internal", "Staff Writer"),
        ("editor", "Editor"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="author_profile",
    )

    profile_image = models.ImageField(upload_to="user-profile-images", null=True, blank=True)
    name = models.CharField(max_length=50, unique=False)  # consider allowing duplicates
    slug = models.SlugField(unique=True, max_length=64, blank=True)
    bio = models.TextField(max_length=500, blank=True)
    x = models.URLField("X Address", blank=True)
    telegram = models.URLField("Telegram Address", blank=True)
    linkedin = models.URLField("LinkedIn Address", blank=True)
    email = models.EmailField("Email Address", max_length=254, blank=True)
    rank = models.CharField(max_length=20, choices=RANK_CHOICES, default="freelancer")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name or (self.user and self.user.get_username()) or "Author"

    def save(self, *args, **kwargs):
        # Decide whether to regenerate the slug
        regenerate = False

        # Regenerate if creating or slug missing
        if not self.pk or not self.slug:
            regenerate = True
        else:
            # If you want the slug to update when the name changes, keep this block.
            # If you prefer permanent slugs, remove this block.
            try:
                old = Author.objects.only("name").get(pk=self.pk)
                if old.name != self.name:
                    regenerate = True
                # If you do not want to change slugs after creation, set regenerate = False here.
            except Author.DoesNotExist:
                regenerate = True

        if regenerate:
            # allow_unicode=False makes ASCII-only slugs; set True if you want Hebrew/Unicode slugs
            self.slug = unique_slugify(self, self.name, allow_unicode=False)

        super().save(*args, **kwargs)

    # helpers
    def is_internal(self):
        return self.rank in ["internal", "editor"]

    def is_editor(self):
        return self.rank == "editor"

    def can_access_dashboard(self):
        return self.rank in ["freelancer", "external", "internal", "editor"]
