# website/tasks_views.py
from django.conf import settings
from django.core.management import call_command
from django.http import JsonResponse, HttpResponseForbidden
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.core.cache import cache
from time import time

CRON_HEADER_NAME = "X-CRON-KEY"
CRON_LOCK_TTL = 50  # seconds; prevent overlap on 1-min schedule

def _authorized(request):
    secret = getattr(settings, "CRON_SECRET", None)
    if not secret:
        # If you forget to set it, fail closed
        return False
    return request.headers.get(CRON_HEADER_NAME) == secret

def _lock(key, ttl=CRON_LOCK_TTL):
    # cache.add returns True only if the key did not exist
    return cache.add(key, f"1:{int(time())}", ttl)

@csrf_exempt
@require_POST
def publish_articles(request):
    if not _authorized(request):
        return HttpResponseForbidden("forbidden")

    lock_key = "cron:publish_articles"
    if not _lock(lock_key):
        return JsonResponse({"ok": True, "skipped": "locked"}, status=200)

    # tune via env if you like; hard-coded defaults work too
    batch_size = int(getattr(settings, "PUBLISH_BATCH_SIZE", 10))
    social_delay = int(getattr(settings, "PUBLISH_SOCIAL_DELAY_SECONDS", 10))

    # calls your management command
    call_command(
        "publish_scheduled_articles",
        batch_size=batch_size,
        social_delay=social_delay,
        verbosity=1,
    )
    return JsonResponse({"ok": True})

@csrf_exempt
@require_POST
def unpin_expired(request):
    if not _authorized(request):
        return HttpResponseForbidden("forbidden")

    lock_key = "cron:unpin_expired"
    if not _lock(lock_key):
        return JsonResponse({"ok": True, "skipped": "locked"}, status=200)

    call_command("unpin_expired_articles", verbosity=1)
    return JsonResponse({"ok": True})
