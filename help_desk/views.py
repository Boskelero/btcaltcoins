# help_desk/views.py
from __future__ import annotations

import json
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse

from .forms import HelpArticleForm, HelpTopicForm
from .models import HelpArticle, HelpTopic


# ────────────────────────────── Helpers ──────────────────────────────

PAGE_SIZE = 8  # unify page size across list + cards for paginator

def _topics_qs():
    """Active topics annotated with published article counts."""
    return (
        HelpTopic.objects.filter(is_active=True)
        .annotate(published_count=Count("articles", filter=Q(articles__is_published=True)))
        .order_by("order", "name")
    )

def _articles_filtered(q: str, topic_slug: str):
    """Base queryset with filters applied."""
    qs = HelpArticle.objects.filter(is_published=True)
    if topic_slug:
        qs = qs.filter(topic__slug=topic_slug)
    if q:
        qs = qs.filter(
            Q(title__icontains=q) |
            Q(summary__icontains=q) |
            Q(body__icontains=q)
        )
    return qs.select_related("topic").order_by("topic__order", "order", "-created_at")


# ────────────────────────────── Pages and sections on Dashboard ────────────────────────────────

@staff_member_required(login_url="login")
def dashboard(request: HttpRequest) -> HttpResponse:
    topics = _topics_qs()
    return render(request, "help_desk/dashboard.html", {"topics": topics})


@staff_member_required(login_url="login")
def help_desk_feature_panel(request: HttpRequest) -> HttpResponse:
    total_articles = HelpArticle.objects.count()
    total_topics = HelpTopic.objects.count()
    return render(
        request,
        "help_desk/feature-panel.html",
        {
            "total_articles": total_articles,
            "total_topics": total_topics,
        },
    )

# ─────────────── HTMX: Display Search result and show all articles ───────────────
@staff_member_required(login_url="login")
def article_list(request: HttpRequest) -> HttpResponse:
    q = (request.GET.get("q") or "").strip()
    topic_slug = (request.GET.get("topic") or "").strip()

    qs = _articles_filtered(q, topic_slug)

    paginator = Paginator(qs, PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page"))

    topics = _topics_qs()
    base_qs = f"q={q}&topic={topic_slug}" if (q or topic_slug) else ""

    return render(
        request,
        "help_desk/article-list.html",
        {
            "page_obj": page_obj,
            "articles": page_obj.object_list,
            "topics": topics,
            "q": q,
            "topic_slug": topic_slug,
            "base_qs": base_qs,
        },
    )


@staff_member_required(login_url="login")
def article_detail(request: HttpRequest, slug: str) -> HttpResponse:
    article = get_object_or_404(HelpArticle, slug=slug, is_published=True)

    prev_item = next_item = None
    pos_in_topic = None
    total_in_topic = 0

    if article.topic_id:
        # Order the topic’s articles the same way you list them
        qs = (HelpArticle.objects
              .filter(is_published=True, topic_id=article.topic_id)
              .order_by("order", "-created_at", "pk")
              .values("slug", "title"))
        items = list(qs)
        total_in_topic = len(items)

        try:
            idx = next(i for i, x in enumerate(items) if x["slug"] == article.slug)
            pos_in_topic = idx + 1  # 1-based
        except StopIteration:
            idx = None

        if idx is not None:
            if idx > 0:
                prev_item = items[idx - 1]
            if idx < total_in_topic - 1:
                next_item = items[idx + 1]

    ctx = {
        "article": article,
        "prev_item": prev_item,
        "next_item": next_item,
        "pos_in_topic": pos_in_topic,       # e.g., 4
        "total_in_topic": total_in_topic,   # e.g., 6
    }
    return render(request, "help_desk/article-detail.html", ctx)


@staff_member_required(login_url="login")
def search(request: HttpRequest) -> HttpResponse:
    q = (request.GET.get("q") or "").strip()
    qs = HelpArticle.objects.filter(is_published=True)
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(summary__icontains=q) | Q(body__icontains=q))
    return render(request, "help_desk/partials/search-results.html", {"results": qs[:20], "q": q})


# ─────────────── Article create/edit (full-page, no HTMX) ───────────────
@staff_member_required(login_url="login")
def article_create(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        form = HelpArticleForm(request.POST, request.FILES)
        if form.is_valid():
            article = form.save(commit=False)
            article.author = request.user
            article.save()
            messages.success(request, "Help article created.")
            return redirect(article.get_absolute_url())
    else:
        form = HelpArticleForm()

    return render(
        request,
        "help_desk/article-form.html",
        {
            "form": form,
            "is_edit": False,
            "action_url": reverse("help_desk:article_create"),
        },
    )


@staff_member_required(login_url="login")
def article_edit(request: HttpRequest, pk: int) -> HttpResponse:
    article = get_object_or_404(HelpArticle, pk=pk)
    if request.method == "POST":
        form = HelpArticleForm(request.POST, request.FILES, instance=article)
        if form.is_valid():
            article = form.save()
            messages.info(request, "Help article updated.")
            return redirect(article.get_absolute_url())
    else:
        form = HelpArticleForm(instance=article)

    return render(
        request,
        "help_desk/article-form.html",
        {
            "form": form,
            "is_edit": True,
            "action_url": reverse("help_desk:article_edit", kwargs={"pk": article.pk}),
            "article": article,
        },
    )
















# ─────────────── HTMX partials: Display all Fqa articles ───────────────
@staff_member_required(login_url="login")
def article_cards(request: HttpRequest) -> HttpResponse:
    q = (request.GET.get("q") or "").strip()
    topic_slug = (request.GET.get("topic") or "").strip()
    page = request.GET.get("page")

    qs = _articles_filtered(q, topic_slug)

    paginator = Paginator(qs, PAGE_SIZE)
    page_obj = paginator.get_page(page)

    params = request.GET.copy()
    params.pop("page", None)
    base_qs = params.urlencode()

    return render(
        request,
        "help_desk/partials/fqa_articles/article-cards.html",
        {
            "articles": page_obj.object_list,
            "page_obj": page_obj,
            "base_qs": base_qs,
        },
    )

# ─────────────── HTMX partials: create topic ───────────────
@staff_member_required(login_url="login")
def topic_new(request: HttpRequest) -> HttpResponse:
    """
    HTMX endpoint to render/submit the Create Topic form inline.
    On success returns a success alert and fires `help-topic-saved`.
    """
    if request.method == "POST":
        form = HelpTopicForm(request.POST)
        if form.is_valid():
            topic = form.save()
            html = render_to_string(
                "help_desk/partials/save-success.html",
                {"message": f"Topic “{topic.name}” created."},
                request=request,
            )
            resp = HttpResponse(html)
            resp["HX-Trigger"] = json.dumps(
                {"help-topic-saved": {"id": topic.id, "slug": topic.slug}}
            )
            return resp
    else:
        form = HelpTopicForm()

    return render(request, "help_desk/partials/topics/topic-form.html", {"form": form})

@staff_member_required(login_url="login")
def topics_grid(request: HttpRequest) -> HttpResponse:
    topics = (
        HelpTopic.objects.filter(is_active=True)
        .annotate(published_count=Count("articles", filter=Q(articles__is_published=True)))
        .order_by("order", "name")
    )
    return render(request, "help_desk/partials/topics/topics-grid.html", {"topics": topics})

# views.py
@staff_member_required(login_url="login")
def topic_edit(request, pk: int) -> HttpResponse:
    """
    HTMX endpoint to render/submit the Edit Topic form inline.
    On success, returns an alert and fires `help-topic-saved` so the grid refreshes.
    """
    topic = get_object_or_404(HelpTopic, pk=pk)

    if request.method == "POST":
        form = HelpTopicForm(request.POST, instance=topic)
        if form.is_valid():
            topic = form.save()
            html = render_to_string(
                "help_desk/partials/save-success.html",
                {
                    "message": f"Topic “{topic.name}” updated.",
                    "level": "info", 
                },
                request=request,
            )
            resp = HttpResponse(html)
            resp["HX-Trigger"] = json.dumps({"help-topic-saved": {"id": topic.id, "slug": topic.slug}})
            return resp
    else:
        form = HelpTopicForm(instance=topic)

    return render(
        request,
        "help_desk/partials/topics/topic-form.html",
        {"form": form, "mode": "edit", "topic": topic},
    )


@staff_member_required(login_url="login")
def topic_delete(request: HttpRequest, pk: int) -> HttpResponse:
    topic = get_object_or_404(HelpTopic, pk=pk)

    if request.method == "POST":
        name = topic.name
        topic.delete()
        messages.error(request, f"Topic '{name}' deleted.")
        response = HttpResponse()
        response["HX-Redirect"] = reverse("help_desk:dashboard")
        return response

    return redirect("help_desk:dashboard")


# help_desk/views.py
from django.views.decorators.http import require_POST

@staff_member_required(login_url="login")
@require_POST
def article_delete(request: HttpRequest, pk: int) -> HttpResponse:
    article = get_object_or_404(HelpArticle, pk=pk)
    title = article.title
    article.delete()
    messages.success(request, f'Help article "{title}" deleted.')

    # If HTMX → redirect via HX-Redirect
    if request.headers.get("HX-Request"):
        resp = HttpResponse(status=204)
        resp["HX-Redirect"] = reverse("help_desk:dashboard")
        return resp

    # Normal POST → redirect to dashboard
    return redirect("help_desk:dashboard")
