# email_marketing/models.py
from django.db import models
from django.utils import timezone
import uuid, secrets

class Subscriber(models.Model):
    CATEGORY_NEWSLETTER = "newsletter"
    CATEGORY_CLIENT = "client"
    CATEGORY_CUSTOMER = "customer"
    CATEGORY_LEAD = "lead"

    CATEGORY_CHOICES = [
        (CATEGORY_NEWSLETTER, "Newsletter"),
        (CATEGORY_CLIENT, "Client"),
        (CATEGORY_CUSTOMER, "Customer"),
        (CATEGORY_LEAD, "Lead"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    email_address = models.EmailField("Email Address", max_length=254, unique=True)
    first_name = models.CharField("First Name", max_length=100, blank=True)
    last_name = models.CharField("Last Name", max_length=100, blank=True)

    # NEW: controlled category instead of free-text source
    category = models.CharField(
        max_length=32,
        choices=CATEGORY_CHOICES,
        default=CATEGORY_NEWSLETTER,
        help_text="Segment this subscriber for targeting.",
    )

    is_active = models.BooleanField(default=True)
    unsubscribed_at = models.DateTimeField(null=True, blank=True)
    consent_given = models.BooleanField(default=True)
    unsubscribe_token = models.CharField(max_length=64, unique=True, editable=False)

    # REMOVE if you don’t need it anymore; otherwise keep it temporarily for migration
    # source = models.CharField(max_length=100, blank=True)

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.email_address

    def save(self, *args, **kwargs):
        if not self.unsubscribe_token:
            self.unsubscribe_token = secrets.token_urlsafe(32)
        super().save(*args, **kwargs)

    def unsubscribe(self):
        self.is_active = False
        self.unsubscribed_at = timezone.now()
        self.save(update_fields=["is_active", "unsubscribed_at"])
