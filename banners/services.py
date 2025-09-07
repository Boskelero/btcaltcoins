# apps/banners/services.py
from django.utils import timezone
from django.db.models import Q
from .models import Banner

def get_banner(position: str):
    now = timezone.now()
    return (
        Banner.objects
        .filter(position=position, active=True)
        .filter(Q(starts_at__lte=now) | Q(starts_at__isnull=True))
        .filter(Q(ends_at__gt=now) | Q(ends_at__isnull=True))
        .order_by("-created_at")
        .first()
    )
