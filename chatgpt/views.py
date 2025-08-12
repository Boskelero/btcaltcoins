from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.http import HttpResponse
from django.shortcuts import render
from django.template.loader import render_to_string

from authors.models import Author
from articles.models import Category  # adjust if your Category model lives elsewhere

@login_required
def chatgpt_dashboard(request):
    # Step 1 only needs the simple form. Authors/categories are fetched for step 2.
    return render(request, "chatgpt-dashboard.html")



from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.http import HttpResponse
from django.template.loader import render_to_string

from chatgpt.core.article_generator import generate_article
from authors.models import Author
from articles.models import Category

@login_required
@require_POST
def generate_article_view(request):
    url          = (request.POST.get("url") or "").strip()
    text_prompt  = (request.POST.get("text_prompt") or "").strip()
    content_type = (request.POST.get("content_type") or "article").strip()

    ok, msg, fields = generate_article(
        content_type=content_type,
        text_prompt=text_prompt or None,
        article_url=url or None,
    )

    # ⬇️ On error, return the error partial with 200 so HTMX swaps it into the target
    if not ok or not fields:
        html = render_to_string(
            "partials/ai_article/result.html",
            {"ok": False, "errors": [msg or "Generation failed."], "data": {}},
            request=request,
        )
        return HttpResponse(html, status=200)

    # Prefill the editor (Step 2)
    draft = {
        "url": url,
        "text_prompt": text_prompt,
        "title": fields.get("title_suggested") or fields.get("title") or "",
        "summary": fields.get("summary") or "",
        "content": fields.get("content") or "",
        "meta_title": fields.get("meta_title") or "",
        "meta_description": fields.get("meta_description") or "",
        "tags": fields.get("tags") or "",
        "slug_suggested": fields.get("slug_suggested") or "",
    }

    ctx = {
        "draft": draft,
        "authors": Author.objects.order_by("name"),
        "categories": Category.objects.order_by("name"),
    }
    html = render_to_string("partials/ai_article/editor-and-publish.html", ctx, request=request)
    return HttpResponse(html, status=200)








@login_required
@require_POST
def preview_article_view(request):
    # Collect everything from Step 2 (still no DB save)
    data = {
        "url":          (request.POST.get("url") or "").strip(),
        "text_prompt":  (request.POST.get("text_prompt") or "").strip(),
        "title":        (request.POST.get("title") or "").strip(),
        "summary":      (request.POST.get("summary") or "").strip(),
        "content":      (request.POST.get("content") or "").strip(),
        "author_id":    (request.POST.get("author_id") or "").strip(),
        "category_ids": request.POST.getlist("categories"),
        "publish_mode": (request.POST.get("publish_mode") or "now").strip(),
        "publish_at":   (request.POST.get("publish_at") or "").strip(),
    }

    errors = []
    if not data["title"]:
        errors.append("Title is required.")
    if not data["content"]:
        errors.append("Content is required.")
    if not data["author_id"]:
        errors.append("Author is required.")
    if not data["category_ids"]:
        errors.append("Select at least one category.")
    if data["publish_mode"] == "schedule" and not data["publish_at"]:
        errors.append("Publish time is required for scheduling.")

    # Resolve names (no save)
    author_name = ""
    if data["author_id"]:
        try:
            author_name = Author.objects.get(pk=data["author_id"]).name
        except Author.DoesNotExist:
            errors.append("Selected author does not exist.")

    from django.db.models import Q
    cats_qs = Category.objects.filter(pk__in=data["category_ids"])
    cat_names = list(cats_qs.values_list("name", flat=True))

    if errors:
        html = render_to_string("partials/ai_article/result.html",
            {"ok": False, "errors": errors, "data": {}},
            request=request)
        return HttpResponse(html, status=400)

    preview = {
        **data,
        "author": author_name,
        "categories": cat_names,
    }

    html = render_to_string("partials/ai_article/result.html",
        {"ok": True, "errors": [], "data": preview},
        request=request)
    return HttpResponse(html, status=200)
