# api/views.py
from __future__ import annotations

import os
import json
import requests
from datetime import timedelta

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.http import JsonResponse
from django.utils.timezone import now
from django.views.decorators.csrf import csrf_exempt

from rest_framework.decorators import api_view

from articles.models import Article, Category, ArticleCategory, Disclaimer
from authors.models import Author

# Read a token from settings or env; leave empty in dev to skip auth
API_SECRET_KEY = getattr(settings, "RECEIVER_API_KEY", None) or os.getenv("RECEIVER_API_KEY", "")

CATEGORY_ROUTING = {
    "news":          {"author": "Alexander", "disclaimer": "Organic"},
    "editorial":     {"author": "xxx",       "disclaimer": "Sponsored"},
    "press release": {"author": "xxx",       "disclaimer": "Press release"},
    "altcoins":      {"author": "xxx",       "disclaimer": "Sponsored"},
    "finance":       {"author": "xx",        "disclaimer": "Sponsored"},
}

DEFAULT_DISCLAIMER_DESCRIPTIONS = {
    "organic": "This article is independent editorial content and is provided for informational purposes only.",
    "sponsored": "This is sponsored content provided by a third party and is for informational purposes only.",
    "press release": "This is a press release distributed for informational purposes.",
}

def _get_or_create_disclaimer(label: str | None) -> Disclaimer:
    lbl = (label or "").strip() or "Sponsored"
    obj = Disclaimer.objects.filter(label__iexact=lbl).first()
    if obj:
        return obj
    desc = DEFAULT_DISCLAIMER_DESCRIPTIONS.get(lbl.lower(), "")
    return Disclaimer.objects.create(label=lbl, description=desc)

def _get_or_create_author(name: str | None) -> Author:
    nm = (name or "").strip() or "X"
    obj = Author.objects.filter(name__iexact=nm).first()
    if obj:
        return obj
    return Author.objects.create(name=nm)

def _to_bool(val) -> bool:
    if isinstance(val, bool):
        return val
    s = str(val or "").strip().lower()
    return s in {"1", "true", "yes", "y", "on"}

def _to_int(val, default=0) -> int:
    try:
        return int(val)
    except Exception:
        return default

@csrf_exempt
@api_view(["POST"])
def receive_article(request):
    # Debug
    print("🛬  receive_article hit")
    print("    path:", request.path, "| auth:", request.headers.get("Authorization"))
    print("    content-type:", request.META.get("CONTENT_TYPE"))
    print("    POST keys:", list(request.POST.keys()), "| FILES:", list(request.FILES.keys()))

    # ── Authorization (skip if no key configured) ──
    if API_SECRET_KEY:
        if request.headers.get("Authorization") != f"Token {API_SECRET_KEY}":
            print("   ❌ Unauthorized token")
            return JsonResponse({"error": "Unauthorized"}, status=401)

    # ── SAFELY extract fields ──
    # For multipart, DO NOT use request.data.copy() (it deep-copies file objects).
    is_multipart = (request.META.get("CONTENT_TYPE") or "").lower().startswith("multipart/")
    if is_multipart:
        data = request.POST.copy()     # form fields only
    else:
        # JSON or x-www-form-urlencoded without files
        try:
            # DRF Request .data is OK for non-multipart; make a shallow dict
            data = dict(request.data)
            # flatten single-value lists
            for k, v in list(data.items()):
                if isinstance(v, list) and len(v) == 1:
                    data[k] = v[0]
        except Exception:
            data = {}

    # If sender used the older "payload_json" wrapper with multipart, merge it
    if "payload_json" in data and not data.get("title"):
        try:
            pj = json.loads(data.get("payload_json") or "{}")
            for k, v in pj.items():
                data[k] = v
            print("    ✅ merged payload_json")
        except Exception as e:
            print("    ⚠️ payload_json parse error:", e)

    try:
        # ── Fields ──
        slug             = (data.get("slug") or "").strip() or None
        meta_title       = (data.get("meta_title") or "").strip()
        meta_description = (data.get("meta_description") or "").strip()
        title            = (data.get("title") or "").strip()
        # accept content or content_html
        content          = (data.get("content") or data.get("content_html") or "").strip()
        raw_categories   = data.get("categories", "")
        is_featured      = _to_bool(data.get("is_featured", False))
        try:
            minutes_from_now = int(data.get("minutes_from_now", 0) or 0)
        except Exception:
            minutes_from_now = 0
        incoming_disc    = (data.get("disclaimer_label") or data.get("disclaimer") or "").strip()
        image_url        = (data.get("image_url") or "").strip()

        if not title or not content:
            msg = {"error": "Missing title or content", "keys": list(data.keys())}
            print("   ❌", msg)
            return JsonResponse(msg, status=400)

        # ── Routing (author + disclaimer) ──
        category_list = [c.strip().lower() for c in str(raw_categories).split(",") if c.strip()]
        routing_key = next((k for k in CATEGORY_ROUTING if k.lower() in category_list), None)
        route_cfg = CATEGORY_ROUTING.get(routing_key or "", {})
        author_obj = _get_or_create_author(route_cfg.get("author") or "xx")
        disc_obj   = _get_or_create_disclaimer(incoming_disc or route_cfg.get("disclaimer") or "Sponsored")

        # ── Cover image: file first, else try image_url ──
        file_path = None
        if "cover_image" in request.FILES:
            img = request.FILES["cover_image"]
            file_path = f"cover-images/ai/{img.name}"
            default_storage.save(file_path, ContentFile(img.read()))
            print("    ✅ saved cover_image file:", file_path)
        elif image_url:
            try:
                resp = requests.get(image_url, timeout=10)
                if resp.status_code == 200 and resp.content:
                    name = image_url.rstrip("/").split("/")[-1] or "cover.jpg"
                    file_path = f"cover-images/ai/{name}"
                    default_storage.save(file_path, ContentFile(resp.content))
                    print("    ✅ fetched image_url:", image_url)
                else:
                    print("    ⚠️ image_url fetch failed:", image_url, "status:", resp.status_code)
            except Exception as e:
                print("    ⚠️ image_url fetch error:", e)

        # ── Publish time ──
        publish_at = now() + timedelta(minutes=minutes_from_now)

        # ── Create Article ──
        article = Article.objects.create(
            slug=slug,
            meta_title=meta_title or title,
            meta_description=meta_description,
            title=title,
            content=content,
            author=author_obj,
            disclaimer=disc_obj,
            ai_generated=True,
            is_featured=is_featured,
            publish_at=publish_at,
        )

        # ── Categories ──
        article.articlecategory_set.all().delete()
        for idx, name in enumerate(category_list):
            try:
                cat = Category.objects.get(name__iexact=name)
                ArticleCategory.objects.create(article=article, category=cat, order=idx)
            except Category.DoesNotExist:
                print(f"⚠️  Category '{name}' not found")

        # ── Social + cover ──
        if any(k in category_list for k in ("news", "editorial")):
            article.social_media_push = True
        if file_path:
            article.cover_image.name = file_path
        article.save()

        # ── Tags (optional) ──
        raw_tags = data.get("tags", "")
        tag_list = [t.strip() for t in str(raw_tags).split(",") if t.strip()]
        if tag_list and hasattr(article, "tags"):
            article.tags.set(tag_list)

        # ── Response ──
        base = getattr(settings, "PUBLIC_BASE_URL", "http://localhost:8001")
        url = f"{base}/article/{article.slug}/"
        print("    ✅ created article:", article.id, "→", url)
        return JsonResponse({"status": "success", "published_url": url}, status=201)

    except Exception as e:
        print("❌ receive_article error:", e)
        return JsonResponse({"status": "error", "message": str(e)}, status=400)
