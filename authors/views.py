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
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.text import slugify
from django.views.decorators.http import require_http_methods

from articles.models import Article, Disclaimer
from authors.models import Author
from .forms import ArticleAuthorForm
from articles.forms import EmailSubscriptionForm

HTMX_HEADER = "HX-Request"
email_subscribe_form = EmailSubscriptionForm()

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

# ---------- Create (role-aware) ----------
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render, redirect
from django.urls import reverse
from django.utils.html import format_html
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from articles.models import Article, Disclaimer
from authors.models import Author


@login_required
@require_http_methods(["GET", "POST"])
def author_article_create(request: HttpRequest) -> HttpResponse:
    def display_user(u):
        return (u.get_full_name() or u.get_username()).strip()

    my_author = get_user_author(request.user)
    user_display = display_user(request.user)

    if request.method == "GET":
        form = ArticleAuthorForm(user=request.user)
        acting_author = form.initial.get("author") or my_author
        return render(
            request,
            "authors/author_article_form.html",
            {"form": form, "user_display": user_display, "acting_author": acting_author},
        )

    # POST
    form = ArticleAuthorForm(request.POST, request.FILES, user=request.user)

    # Keep “Writing as” label in sync if errors
    acting_author = my_author
    if request.user.is_staff or request.user.is_superuser:
        sel_id = request.POST.get("author")
        if sel_id:
            acting_author = Author.objects.filter(pk=sel_id).first() or my_author

    if not form.is_valid():
        # return 200 so HTMX swaps the form with inline errors
        return render(
            request,
            "authors/author_article_form.html",
            {"form": form, "user_display": user_display, "acting_author": acting_author},
        )

    cd = form.cleaned_data
    publish_mode = cd.get("publish_mode") or "now"
    publish_at   = _aware(cd.get("publish_at"))

    article: Article = form.save(commit=False)

    # Lock down for non-staff
    if not (request.user.is_staff or request.user.is_superuser):
        if my_author:
            article.author = my_author
        if getattr(my_author, "rank", "") == "external":
            sponsor = Disclaimer.objects.filter(label__icontains="sponsor").first()
            if sponsor:
                article.disclaimer = sponsor

    # Slug + publish flags
    article.slug = _unique_slug(article.title)

    if publish_mode == "schedule":
        if not publish_at:
            form.add_error("publish_at", "Select a date/time for scheduled publish.")
            return render(
                request,
                "authors/author_article_form.html",
                {"form": form, "user_display": user_display, "acting_author": acting_author},
            )
        article.publish_at = publish_at
        article.published = False
    else:
        article.publish_at = timezone.now()
        article.published = True

    article.save()
    form.save_m2m()

    # ✅ Flash message with link (View for published, Preview for scheduled)
    if article.published:
        url = reverse("articles:article_page", kwargs={"slug": article.slug})
        messages.success(
            request,
            format_html('✅ Article published: “{}”. <a href="{}" target="_blank" rel="noopener">View</a>.',
                        article.title, url)
        )
    else:
        url = reverse("articles:preview_article", kwargs={"slug": article.slug})
        messages.success(
            request,
            format_html('✅ Article scheduled: “{}”. <a href="{}" target="_blank" rel="noopener">Preview</a>.',
                        article.title, url)
        )

    # ✅ HTMX: redirect back to dashboard (messages will display there)
    if request.headers.get("HX-Request"):
        resp = HttpResponse(status=204)
        resp["HX-Redirect"] = reverse("authors:dashboard")
        return resp

    # Non-HTMX fallback
    return redirect("authors:dashboard")


# ---------- Dashboard + list (unchanged, keep your working versions) ----------
@login_required
def author_dashboard(request: HttpRequest) -> HttpResponse:
    author = _author_only_or_login(request)
    if not isinstance(author, Author):
        return author
    ctx = {
        "author": author,
        "total_articles": Article.objects.filter(author=author).count(),
        "published_count": Article.objects.filter(author=author, published=True).count(),
        "draft_count": Article.objects.filter(author=author, published=False).count(),
    }
    return render(request, "dashboard/dashboard.html", ctx)

@login_required
def author_articles_list(request: HttpRequest) -> HttpResponse:
    author = _author_only_or_login(request)
    if not isinstance(author, Author):
        return author

    q = (request.GET.get("q") or "").strip()
    sort = (request.GET.get("sort") or "newest").strip()
    page = request.GET.get("page", 1)
    fragment = (request.GET.get("fragment") or "").strip()
    embed = request.GET.get("embed") in ("1", "true", "True")

    qs = Article.objects.filter(author=author)
    if q:
        qs = qs.filter(Q(title__icontains=q))

    order_map = {"newest": ("-publish_at", "-created_at"), "oldest": ("publish_at", "created_at")}
    qs = qs.order_by(*order_map.get(sort, order_map["newest"]))

    paginator = Paginator(qs, 10)
    page_obj = paginator.get_page(page)

    ctx = {
        "articles": page_obj.object_list,
        "page_obj": page_obj,
        "paginator": paginator,
        "current_q": q,
        "current_sort": sort,
        "embed": embed,
        "push_url": "false" if embed else "true",
    }

    if request.headers.get(HTMX_HEADER):
        if fragment == "table":
            return render(request, "dashboard/_articles_table_fragment.html", ctx)
        if fragment == "widget":
            return render(request, "dashboard/_articles_widget.html", ctx)

    return render(request, "dashboard/articles_page.html", ctx)

# ---------- Public author page ----------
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
