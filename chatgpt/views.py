# chatgpt/views.py
from __future__ import annotations
from datetime import datetime
from typing import Optional

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render, redirect
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.safestring import mark_safe
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from articles.models import Article
from chatgpt.core.article_generator import generate_article
from chatgpt.forms import ArticleDraftForm
from prompts.models import PromptTemplate
import json

HTMX_HEADER = "HX-Request"


# ── Helpers ──────────────────────────────────────────────────────────────────
def _trigger(resp: HttpResponse, **events) -> HttpResponse:
    # e.g. _trigger(resp, articlesChanged=True)
    if events:
        resp["HX-Trigger"] = json.dumps(events)
    return resp

def _unique_slug_from_title(title: str) -> str:
    base = slugify(title)[:180] or "untitled"
    slug = base
    i = 2
    while Article.objects.filter(slug=slug).exists():
        slug = f"{base}-{i}"
        i += 1
    return slug

def _ensure_aware(dt: Optional[datetime]) -> Optional[datetime]:
    if not dt:
        return None
    return timezone.make_aware(dt, timezone.get_current_timezone()) if timezone.is_naive(dt) else dt


# ── Feature panel (HTMX fragment) ────────────────────────────────────────────
@login_required
def chatgpt_feature_panel(request: HttpRequest) -> HttpResponse:
    total = Article.objects.count()
    ai_total = Article.objects.filter(ai_generated=True).count()
    published = Article.objects.filter(ai_generated=True, published=True).count()
    scheduled = Article.objects.filter(ai_generated=True, published=False).count()

    ctx = {
        "total": total,
        "ai_total": ai_total,
        "published": published,
        "scheduled": scheduled,
    }
    return render(request, "chatgpt/feature-panel.html", ctx)


# ── Dashboard (shell) ────────────────────────────────────────────────────────
@login_required
def chatgpt_dashboard(request: HttpRequest) -> HttpResponse:
    chatgpt_prompts = (
        PromptTemplate.objects
        .filter(app="chatgpt", is_active=True)
        .order_by("category", "name")
    )
    return render(
        request,
        "chatgpt-dashboard.html",
        {
            "form_media": ArticleDraftForm().media,
            "chatgpt_prompts": chatgpt_prompts,
        },
    )


# ── Paginated Article list (HTMX partial) ────────────────────────────────────
@login_required
def paginated_article_list(request: HttpRequest) -> HttpResponse:
    """
    Filters:
      - q: search title/content
      - ai: "" | "ai" | "human"
      - pub: "" | "published" | "scheduled"
      - sort: "newest" | "title" | "publish_at" | "ai_first" | "human_first"
      - page: page number
    """
    q       = (request.GET.get("q") or "").strip()
    ai      = (request.GET.get("ai") or "").strip()
    pub     = (request.GET.get("pub") or "").strip()
    sort    = (request.GET.get("sort") or "newest").strip()
    page_no = request.GET.get("page", 1)

    qs = Article.objects.all()

    # Search
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(content__icontains=q))

    # AI / Human filter
    if ai == "ai":
        qs = qs.filter(ai_generated=True)
    elif ai == "human":
        qs = qs.filter(ai_generated=False)

    # Publication filter
    if pub == "published":
        qs = qs.filter(published=True)
    elif pub == "scheduled":
        qs = qs.filter(published=False)

    # Sorting
    if sort == "title":
        qs = qs.order_by("title", "-created_at")
    elif sort == "publish_at":
        qs = qs.order_by("-publish_at", "-created_at")
    elif sort == "ai_first":
        qs = qs.order_by("-ai_generated", "-created_at")
    elif sort == "human_first":
        qs = qs.order_by("ai_generated", "-created_at")
    else:  # "newest"
        qs = qs.order_by("-created_at")

    paginator = Paginator(qs, 6)
    page_obj = paginator.get_page(page_no)

    ctx = {
        "articles": page_obj.object_list,
        "paginator": paginator,
        "page_obj": page_obj,
        "current_q": q,
        "current_ai": ai,
        "current_pub": pub,
        "current_sort": sort,
    }
    html = render_to_string("partials/ai_article/article_card.html", ctx, request=request)
    return HttpResponse(html)


# ── Generate draft (no DB write) ─────────────────────────────────────────────
@login_required
@require_POST
def generate_article_view(request: HttpRequest) -> HttpResponse:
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


# ── Save article (triggers list + feature refresh) ───────────────────────────
@login_required
@require_POST
def save_article_view(request: HttpRequest) -> HttpResponse:
    form = ArticleDraftForm(request.POST, request.FILES)
    if not form.is_valid():
        html = render_to_string("partials/ai_article/draft_form.html", {"form": form}, request=request)
        return HttpResponse(html, status=400)

    cd = form.cleaned_data
    publish_mode: str = cd.get("publish_mode") or "now"
    publish_at: Optional[datetime] = _ensure_aware(cd.get("publish_at"))

    article: Article = form.save(commit=False)
    article.slug = _unique_slug_from_title(cd["title"])

    if not article.keywords and cd.get("tags"):
        article.keywords = cd["tags"]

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
    form.save_m2m()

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
    # Fire an event the feature panel listens for
    return _trigger(HttpResponse(html, status=200), articlesChanged=True)






