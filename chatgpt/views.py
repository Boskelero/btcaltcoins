# chatgpt/views.py
from __future__ import annotations

from datetime import datetime
from typing import Optional

# ── Django ───────────────────────────────────────────────────────────────────
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.safestring import mark_safe
from django.utils.text import slugify
from django.views.decorators.http import require_POST

# ── Project ──────────────────────────────────────────────────────────────────
from articles.models import Article
from chatgpt.core.article_generator import generate_article
from chatgpt.forms import ArticleDraftForm
from prompts.models import PromptTemplate

HTMX_HEADER = "HX-Request"


# ── Helpers ──────────────────────────────────────────────────────────────────
def _is_htmx(request: HttpRequest) -> bool:
    return bool(request.headers.get(HTMX_HEADER))


def _unique_slug_from_title(title: str) -> str:
    base = slugify(title)[:180] or "untitled"
    slug = base
    i = 2
    while Article.objects.filter(slug=slug).exists():
        slug = f"{base}-{i}"
        i += 1
    return slug


def _ensure_aware(dt: Optional[datetime]) -> Optional[datetime]:
    """Ensure a datetime is timezone-aware in current TZ."""
    if not dt:
        return None
    return timezone.make_aware(dt, timezone.get_current_timezone()) if timezone.is_naive(dt) else dt


# ── Views ────────────────────────────────────────────────────────────────────
@login_required
def chatgpt_dashboard(request: HttpRequest) -> HttpResponse:
    page_num = request.GET.get("page", 1)
    qs = Article.objects.order_by("-created_at")
    page = Paginator(qs, 4).get_page(page_num)

    chatgpt_prompts = (
        PromptTemplate.objects
        .filter(app="chatgpt", is_active=True)
        .order_by("category", "name")
    )

    ctx = {
        "articles": page.object_list,
        "paginator": page.paginator,
        "page_obj": page,
        "form_media": ArticleDraftForm().media,
        "chatgpt_prompts": chatgpt_prompts,  # ← add this
    }

    if _is_htmx(request):
        html = render_to_string("partials/ai_article/article_card.html", ctx, request=request)
        return HttpResponse(html)

    return render(request, "chatgpt-dashboard.html", ctx)


@login_required
@require_POST
def generate_article_view(request: HttpRequest) -> HttpResponse:
    """
    Step 1 → call the generator and return a draft form (no DB writes).
    """
    text_prompt = (request.POST.get("text_prompt") or "").strip()
    content_type = (request.POST.get("content_type") or "article").strip()

    ok, msg, fields = generate_article(
        content_type=content_type,
        text_prompt=text_prompt or None,
    )
    if not ok or not fields:
        html = render_to_string(
            "partials/ai_article/result.html",
            {"ok": False, "errors": [msg or "Generation failed."], "data": {}},
            request=request,
        )
        return HttpResponse(html, status=200)
    
    initial = {
        "title":            fields.get("title_suggested") or fields.get("title") or "",
        "content":          mark_safe(fields.get("content") or ""),
        "meta_title":       fields.get("meta_title") or "",
        "meta_description": fields.get("meta_description") or "",
        "tags":             fields.get("tags") or "",
        "keywords":         "", 
        "ai_generated":     True,                      
    }
    form = ArticleDraftForm(initial=initial)


    html = render_to_string("partials/ai_article/draft_form.html", {"form": form}, request=request)
    return HttpResponse(html)
@login_required
@require_POST
def save_article_view(request: HttpRequest) -> HttpResponse:
    form = ArticleDraftForm(request.POST, request.FILES)
    if not form.is_valid():
        html = render_to_string("partials/ai_article/draft_form.html", {"form": form}, request=request)
        return HttpResponse(html, status=400)

    cd = form.cleaned_data

    # Publish timing (use cleaned values)
    publish_mode: str = cd.get("publish_mode") or "now"
    publish_at: Optional[datetime] = cd.get("publish_at")
    publish_at = _ensure_aware(publish_at)

    # Build the Article (values from the form are already applied)
    article: Article = form.save(commit=False)
    article.slug = _unique_slug_from_title(cd["title"])

    # Optionally mirror tags to SEO keywords if empty
    if not article.keywords and cd.get("tags"):
        article.keywords = cd["tags"]

    # (Optional) Be explicit about flags:
    # article.ai_generated = cd.get("ai_generated", False)
    # article.google_index = cd.get("google_index", True)

    # Publish now vs schedule
    if publish_mode == "schedule":
        if not publish_at:
            form.add_error("publish_at", "Select a date/time for scheduled publish.")
            html = render_to_string("partials/ai_article/draft_form.html", {"form": form}, request=request)
            return HttpResponse(html, status=400)
        article.publish_at = publish_at
        article.published = False
    else:
        article.publish_at = timezone.now()
        article.published = True

    article.save()
    form.save_m2m()  # categories, tags, etc.

    success_ctx = {
        "ok": True,
        "errors": [],
        "data": {
            "id": article.id,
            "title": article.title,
            "slug": article.slug,
            "published": article.published,
            "publish_at": article.publish_at,
        },
        "message": "✅ Article saved successfully.",
    }
    html = render_to_string("partials/ai_article/result.html", success_ctx, request=request)
    return HttpResponse(html, status=200)
