from django.utils import timezone
from .models import Banner

def get_banner(position: str):
    try:
        b = Banner.objects.get(position=position, active=True)
    except Banner.DoesNotExist:
        return None
    return b if b.is_live(timezone.now()) else None
