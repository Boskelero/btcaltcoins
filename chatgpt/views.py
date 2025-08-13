# chatgpt/views.py
from __future__ import annotations

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.template.loader import render_to_string
from django.utils.safestring import mark_safe
from django.views.decorators.http import require_POST

from articles.models import Article
from chatgpt.core.article_generator import generate_article
from chatgpt.forms import ArticleDraftForm


HTMX_HEADER: str = "HX-Request"


def _is_htmx(request: HttpRequest) -> bool:
    return bool(request.headers.get(HTMX_HEADER))


@login_required
def chatgpt_dashboard(request: HttpRequest) -> HttpResponse:
    """
    Dashboard with generator panel + simple paginated list of articles.
    When requested via HTMX, returns just the article list items partial.
    """
    page_num = request.GET.get("page", 1)
    qs = Article.objects.order_by("-created_at")
    page = Paginator(qs, 6).get_page(page_num)

    ctx = {
        "articles": page.object_list,
        "paginator": page.paginator,
        "page_obj": page,
        # Load CKEditor5 widget JS/CSS once (render {{ form_media }} in template <head>)
        "form_media": ArticleDraftForm().media,
    }

    if _is_htmx(request):
        html = render_to_string(
            "partials/ai_article/article_card.html",
            ctx,
            request=request,
        )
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
        "content":          mark_safe(fields.get("content") or ""),  # feed HTML straight into the widget
        "meta_title":       fields.get("meta_title") or "",
        "meta_description": fields.get("meta_description") or "",
        "tags":             fields.get("tags") or "",
    }
    form = ArticleDraftForm(initial=initial)

    html = render_to_string(
        "partials/ai_article/draft_form.html",
        {"form": form},
        request=request,
    )
    return HttpResponse(html)


@login_required
@require_POST
def preview_article_view(request: HttpRequest) -> HttpResponse:
    """
    Step 2 → validate the draft form and render a preview (still no DB writes).
    """
    form = ArticleDraftForm(request.POST, request.FILES)
    if not form.is_valid():
        html = render_to_string(
            "partials/ai_article/draft_form.html",
            {"form": form},
            request=request,
        )
        return HttpResponse(html, status=400)

    html = render_to_string(
        "partials/ai_article/result.html",
        {"ok": True, "errors": [], "data": form.cleaned_data},
        request=request,
    )
    return HttpResponse(html)
