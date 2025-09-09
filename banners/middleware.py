# apps/banners/middleware.py
from django.conf import settings
from banners.bot import is_bot  # for BotFlagMiddleware

class BotFlagMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.is_bot = is_bot(request)
        return self.get_response(request)


class RobotsHeaderMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        # normalize MEDIA_URL and prebuild the prefix we care about
        media_url = getattr(settings, "MEDIA_URL", "/media/")
        if not media_url.startswith("/"):
            media_url = "/" + media_url
        self.banner_prefix = media_url.rstrip("/") + "/banners/"

    def __call__(self, request):
        resp = self.get_response(request)

        # Only tag banner assets under MEDIA_URL/banners/
        if request.path.startswith(self.banner_prefix):
            resp["X-Robots-Tag"] = "noindex, noimageindex, noarchive"
            resp["Cache-Control"] = "private, no-store"
            resp["Referrer-Policy"] = "no-referrer"

        return resp
