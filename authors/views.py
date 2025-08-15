# authors/views.py
from __future__ import annotations

from datetime import datetime
from typing import Optional

from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.text import slugify
from django.views.decorators.http import require_http_methods

from articles.models import Article, Disclaimer
from authors.models import Author
from .forms import ArticleAuthorForm, ArticleForm
from articles.forms import EmailSubscriptionForm

HTMX_HEADER = "HX-Request"
email_subscribe_form = EmailSubscriptionForm()

# ── Helpers ─────────────────────────────────────────────────────────
def get_user_author(user) -> Optional[Author]:
    return getattr(user, "author_profile", None)

def _unique_slug(title: str) -> str:
    base = slugify(title)[:180] or "untitled"
    slug, i = base, 2
    while Article.objects.filter(slug=slug).exists():
        slug = f"{base}-{i}"; i += 1
    return slug

def _aware(dt: Optional[datetime]) -> Optional[datetime]:
    if not dt:
        return None
    if timezone.is_naive(dt):
        return timezone.make_aware(dt, timezone.get_current_timezone())
    return dt

def _author_only_or_login(request: HttpRequest) -> Author | HttpResponse:
    author = get_user_author(request.user)
    if not (request.user.is_authenticated and author and author.can_access_dashboard()):
        return redirect_to_login(request.get_full_path(), login_url=reverse_lazy("login"))
    return author

# ── Role-aware create ───────────────────────────────────────────────
@login_required
@require_http_methods(["GET", "POST"])
def author_article_create(request: HttpRequest) -> HttpResponse:
    if request.method == "GET":
        form = ArticleAuthorForm(user=request.user)
        return render(request, "authors/author_article_form.html", {"form": form})

    form = ArticleAuthorForm(request.POST, request.FILES, user=request.user)
    if not form.is_valid():
        return render(request, "authors/author_article_form.html", {"form": form}, status=400)

    cd = form.cleaned_data
    publish_mode = cd.get("publish_mode") or "now"
    publish_at = _aware(cd.get("publish_at"))

    article: Article = form.save(commit=False)

    if not (request.user.is_staff or request.user.is_superuser):
        my_author = Author.objects.filter(user=request.user).first()
        if my_author:
            article.author = my_author
        if getattr(my_author, "rank", "") == "external":
            sponsor = Disclaimer.objects.filter(label__icontains="sponsor").first()
            if sponsor:
                article.disclaimer = sponsor

    article.slug = _unique_slug(article.title)

    if publish_mode == "schedule":
        if not publish_at:
            form.add_error("publish_at", "Select a date/time for scheduled publish.")
            return render(request, "authors/author_article_form.html", {"form": form}, status=400)
        article.publish_at = publish_at
        article.published = False
    else:
        article.publish_at = timezone.now()
        article.published = True

    article.save()
    form.save_m2m()
    return render(request, "authors/author_article_success.html", {"article": article})

# ── Dashboard ───────────────────────────────────────────────────────

# ── Articles list (HTMX) ────────────────────────────────────────────


# authors/views.py


from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils.text import slugify  # not used here but handy
from articles.models import Article
from authors.models import Author

HTMX_HEADER = "HX-Request"


def _author_only_or_login(request: HttpRequest) -> Author | HttpResponse:
    """Return Author profile or redirect to login if not allowed."""
    author = getattr(request.user, "author_profile", None)
    if not (request.user.is_authenticated and author and author.can_access_dashboard()):
        return redirect_to_login(request.get_full_path(), login_url="login")
    return author


@login_required
def author_dashboard(request: HttpRequest) -> HttpResponse:
    """Dashboard page — we HTMX-load the article widget into it."""
    author = _author_only_or_login(request)
    if not isinstance(author, Author):
        return author
    # Any stats you want:
    ctx = {
        'author':author,
        "total_articles": Article.objects.filter(author=author).count(),
        "published_count": Article.objects.filter(author=author, published=True).count(),
        "draft_count": Article.objects.filter(author=author, published=False).count(),
    }
    return render(request, "dashboard/dashboard.html", ctx)


@login_required
def author_articles_list(request: HttpRequest) -> HttpResponse:
    """
    One endpoint, three render modes:
      - full page (non-HTMX): authors/dashboard/articles_page.html
      - widget (HTMX):       authors/dashboard/_articles_widget.html
      - table (HTMX):        authors/dashboard/_articles_table.html
    """
    author = _author_only_or_login(request)
    if not isinstance(author, Author):
        return author

    # Inputs
    q        = (request.GET.get("q") or "").strip()
    sort     = (request.GET.get("sort") or "newest").strip()   # newest | oldest
    page     = request.GET.get("page", 1)
    fragment = (request.GET.get("fragment") or "").strip()     # "", "widget", "table"
    embed    = bool(request.GET.get("embed"))                  # dashboard widget mode

    # Query
    qs = Article.objects.filter(author=author)
    if q:
        qs = qs.filter(Q(title__icontains=q))

    order_map = {
        "newest": ("-publish_at", "-created_at"),
        "oldest": ("publish_at", "created_at"),
    }
    qs = qs.order_by(*order_map.get(sort, order_map["newest"]))

    paginator = Paginator(qs, 3)  # page size
    page_obj  = paginator.get_page(page)
    embed = request.GET.get("embed") in ("1", "true", "True")

    ctx = {
        "articles": page_obj.object_list,
        "page_obj": page_obj,
        "paginator": paginator,
        "current_q": q,
        "current_sort": sort,
        "embed": embed,
        "push_url": "false" if embed else "true",
        "embed": embed,
    }

    if request.headers.get(HTMX_HEADER):
        if fragment == "table":
            return render(request, "dashboard/_articles_table_fragment.html", ctx)
        if fragment == "widget":
            return render(request, "dashboard/_articles_widget.html", ctx)


    # Full page for direct visits
    return render(request, "dashboard/articles_page.html", ctx)


# ── Simple create/edit (optional) ───────────────────────────────────
@login_required
def my_article_create(request: HttpRequest) -> HttpResponse:
    author = _author_only_or_login(request)
    if not isinstance(author, Author):
        return author

    if request.method == "POST":
        form = ArticleForm(request.POST, request.FILES)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.author = author
            obj.slug = _unique_slug(obj.title)
            if not obj.publish_at:
                obj.publish_at = timezone.now()
            obj.save()
            form.save_m2m()
            return redirect(reverse("authors:author-my-articles"))  # ✅ correct namespace
    else:
        form = ArticleForm()

    return render(request, "dashboard/article_form.html", {"form": form})

# ── Public author page ──────────────────────────────────────────────
def view_author(request: HttpRequest, slug: str) -> HttpResponse:
    author = get_object_or_404(Author, slug=slug)
    featured_articles = Article.objects.filter(published=True).order_by("-created_at")[:3]
    latest_news = Article.objects.filter(published=True, author=author).order_by("-publish_at")[:3]

    news_articles = Article.objects.filter(published=True, author=author).order_by("-publish_at")
    page_obj = Paginator(news_articles, 4).get_page(request.GET.get("page", 1))

    ctx = {
        "author": author,
        "featured_articles": featured_articles,
        "latest_news": latest_news,
        "page_obj": page_obj,
        "email_subscribe_form": email_subscribe_form,
    }
    template = "cotton/article_list.html" if request.headers.get(HTMX_HEADER) else "author-page.html"
    return render(request, template, ctx)
