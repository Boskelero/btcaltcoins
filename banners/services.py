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


def sweep_banner_status():
    now = timezone.now()

    # 1) Deactivate anything that has ended
    Banner.objects.filter(
        active=True, ends_at__isnull=False, ends_at__lte=now
    ).update(active=False)

    # 2) For each position, promote a scheduled banner whose window includes 'now'
    #    (starts_at must be set and <= now; ends_at > now or NULL).
    positions = Banner.objects.values_list("position", flat=True).distinct()

    for pos in positions:
        candidate = (
            Banner.objects.filter(position=pos, active=False)
            .filter(starts_at__isnull=False, starts_at__lte=now)
            .filter(Q(ends_at__gt=now) | Q(ends_at__isnull=True))
            .order_by("-starts_at", "-created_at")  # newest start wins; fallback newest created
            .first()
        )
        if candidate:
            # Make room (respect unique_active_banner_per_position)
            Banner.objects.filter(position=pos, active=True).exclude(pk=candidate.pk).update(active=False)
            # Promote candidate
            Banner.objects.filter(pk=candidate.pk, active=False).update(active=True)
