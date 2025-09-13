# api/views.py (or wherever your receive_article view lives)

from __future__ import annotations

import os
from datetime import timedelta

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.http import JsonResponse
from django.utils.timezone import now
from rest_framework.decorators import api_view

from articles.models import (
    Article, Author, Category, ArticleCategory, Disclaimer
)

API_SECRET_KEY = os.getenv("API_SECRET_KEY_SUPERBRAIN")

# ─────────────────────────────────────────────────────────────────────────────
# Category routing → default author & disclaimer labels
# ─────────────────────────────────────────────────────────────────────────────
CATEGORY_ROUTING = {
    "news":       {"author": "Alexander",  "disclaimer": "Organic"},
    "editorial":  {"author": "Cryptonic",  "disclaimer": "Sponsored"},
    "press release": {"author": "Cryptonic", "disclaimer": "Press release"},
    "altcoins":   {"author": "Cryptonic",  "disclaimer": "Sponsored"},
    "finance":    {"author": "Cryptonic",  "disclaimer": "Sponsored"},
}

# Default disclaimer texts when we must create a missing Disclaimer row.
DEFAULT_DISCLAIMER_DESCRIPTIONS = {
    "organic": (
        "This article is independent editorial content and is provided for informational "
        "purposes only. It is not investment, legal, or tax advice."
    ),
    "sponsored": (
        "This is sponsored content provided by a third party and is for informational "
        "purposes only. It does not constitute investment, legal, or tax advice."
    ),
    "press release": (
        "This is a press release distributed for informational purposes. Cryptonic does "
        "not endorse or independently verify the claims herein."
    ),
}

def _get_or_create_disclaimer(label: str | None) -> Disclaimer:
    """
    Case-insensitive get, create if missing with a default description.
    Falls back to 'Sponsored' if label is empty.
    """
    lbl = (label or "").strip() or "Sponsored"
    obj = Disclaimer.objects.filter(label__iexact=lbl).first()
    if obj:
        return obj
    desc = DEFAULT_DISCLAIMER_DESCRIPTIONS.get(lbl.lower(), "")
    return Disclaimer.objects.create(label=lbl, description=desc)

def _get_or_create_author(name: str | None) -> Author:
    """
    Case-insensitive get, create if missing with a minimal profile.
    Fallback to 'Cryptonic' if the name is empty.
    """
    nm = (name or "").strip() or "Cryptonic"
    # If your Author model is linked to User, adapt this accordingly.
    obj = Author.objects.filter(name__iexact=nm).first()
    if obj:
        return obj
    return Author.objects.create(name=nm)

def _to_bool(val) -> bool:
    if isinstance(val, bool):
        return val
    s = str(val or "").strip().lower()
    return s in {"1", "true", "yes", "y", "on"}

# ─────────────────────────────────────────────────────────────────────────────
# Receiver endpoint
# ─────────────────────────────────────────────────────────────────────────────
@api_view(["POST"])
def receive_article(request):
    # ── Authorization ──
    if request.headers.get("Authorization") != f"Token {API_SECRET_KEY}":
        return JsonResponse({"error": "Unauthorized"}, status=401)

    try:
        # ── Required / common payload fields ──
        slug             = (request.data.get("slug") or "").strip() or None
        meta_title       = (request.data.get("meta_title") or "").strip()
        meta_description = (request.data.get("meta_description") or "").strip()
        title            = (request.data.get("title") or "").strip()
        content          = (request.data.get("content") or "").strip()
        raw_categories   = request.data.get("categories", "")
        is_featured      = _to_bool(request.data.get("is_featured", False))
        minutes_from_now = int(request.data.get("minutes_from_now", 0) or 0)
        incoming_disc    = (request.data.get("disclaimer_label") or request.data.get("disclaimer") or "").strip()

        if not title or not content:
            return JsonResponse({"error": "Missing title or content"}, status=400)

        # ── Determine routing (author & disclaimer) ──
        category_list = [c.strip().lower() for c in raw_categories.split(",") if c.strip()]
        routing_key = next((k for k in CATEGORY_ROUTING if k.lower() in category_list), None)

        author_name = None
        route_disc  = None

        if routing_key:
            route_cfg  = CATEGORY_ROUTING[routing_key]
            author_name = route_cfg.get("author")
            route_disc  = route_cfg.get("disclaimer")

        # Prefer explicit disclaimer from payload → then route → fallback
        disc_obj = _get_or_create_disclaimer(incoming_disc or route_disc or "Sponsored")
        author_obj = _get_or_create_author(author_name or "Cryptonic")

        # ── Cover image (optional) ──
        file_path = None
        if "cover_image" in request.FILES:
            img = request.FILES["cover_image"]
            file_path = f"cover-images/ai/{img.name}"
            # Save to your configured storage (local, GCS, S3, etc.)
            default_storage.save(file_path, ContentFile(img.read()))

        # ── Publish time ──
        publish_at = now() + timedelta(minutes=minutes_from_now)

        # ── Create Article ──
        article = Article.objects.create(
            slug=slug,
            meta_title=meta_title,
            meta_description=meta_description,
            title=title,
            content=content,
            author=author_obj,
            disclaimer=disc_obj,
            ai_generated = True,
            is_featured=is_featured,
            publish_at=publish_at,
        )

        # ── Categories (preserve order) ──
        article.articlecategory_set.all().delete()
        for idx, name in enumerate(category_list):
            try:
                cat = Category.objects.get(name__iexact=name)
                ArticleCategory.objects.create(article=article, category=cat, order=idx)
            except Category.DoesNotExist:
                # Soft-fail: keep going if a category isn’t present
                print(f"⚠️  Category '{name}' not found")

        # ── Social push + cover image assign ──
        if any(k in category_list for k in ("news", "editorial")):
            article.social_media_push = True
        if file_path:
            article.cover_image.name = file_path
        article.save()

        # ── Tags (optional) ──
        raw_tags = request.data.get("tags", "")
        tag_list = [t.strip() for t in raw_tags.split(",") if t.strip()]
        if tag_list:
            article.tags.set(tag_list)

        # ── Response ──
        # Use your public base URL; include preview token if you use gated previews
        base = "https://www.cryptonic.co"
        url = f"{base}/article/{article.slug}/?token={article.preview_token}"
        return JsonResponse({"status": "success", "published_url": url}, status=201)

    except Exception as e:
        # Keep 400 to signal client error; log server-side for details if needed.
        return JsonResponse({"status": "error", "message": str(e)}, status=400)
