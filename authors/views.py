# authors/views.py
from __future__ import annotations

# ── Standard library
import os
import uuid
import mimetypes
import urllib.request
from urllib.parse import urlparse
from datetime import datetime
from typing import Optional

# ── Django core
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.core.files.base import ContentFile, File
from django.core.files.storage import default_storage
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import (
    HttpRequest,
    HttpResponse,
    HttpResponseBadRequest,
    HttpResponseForbidden,
)
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.html import format_html
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.text import Truncator, slugify
from django.views.decorators.http import require_http_methods, require_POST

# ── Local apps
from email_marketing.forms import SimpleEmailForm
from articles.models import Article, Disclaimer
from authors.models import Author
from .forms import ArticleAuthorForm, AuthorEditForm
from image_generator.models import ImageStyle
from image_generator.core.generator import generate_image
from chatgpt.forms import ArticleDraftForm
from articles.utils.social_push import push_social_for_article
from django.db import transaction

HTMX_HEADER = "HX-Request"
email_subscribe_form = SimpleEmailForm()

# ───────── Helpers ─────────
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

def _image_styles():
    return ImageStyle.objects.filter(is_active=True).order_by("order", "name")

# ───────── Create article ─────────
@login_required
@require_http_methods(["GET", "POST"])
def author_article_create(request: HttpRequest) -> HttpResponse:
    def display_user(u):
        return (u.get_full_name() or u.get_username()).strip()

    my_author    = get_user_author(request.user)
    user_display = display_user(request.user)
    action_url   = reverse("authors:create-article")

    if request.method == "GET":
        form = ArticleAuthorForm(user=request.user)
        acting_author = form.initial.get("author") or my_author
        return render(
            request,
            "authors/forms/create-and-edit-article-form.html",
            {
                "form": form,
                "user_display": user_display,
                "acting_author": acting_author,
                "is_edit": False,
                "action_url": action_url,
                "hx_enabled": False,
                "image_styles": _image_styles(),
            },
        )

    # --- POST ---
    post_data = request.POST
    if not (request.user.is_staff or request.user.is_superuser):
        post_data = request.POST.copy()
        if my_author and not post_data.get("author"):
            post_data["author"] = str(my_author.pk)

    form = ArticleAuthorForm(post_data, request.FILES, user=request.user)

    acting_author = my_author
    if request.user.is_staff or request.user.is_superuser:
        sel_id = request.POST.get("author")
        if sel_id:
            acting_author = Author.objects.filter(pk=sel_id).first() or my_author

    if not form.is_valid():
        return render(
            request,
            "authors/forms/create-and-edit-article-form.html",
            {
                "form": form,
                "user_display": user_display,
                "acting_author": acting_author,
                "is_edit": False,
                "action_url": action_url,
                "hx_enabled": False,
                "image_styles": _image_styles(),
            },
        )

    cd = form.cleaned_data
    publish_mode = cd.get("publish_mode") or "now"
    publish_at   = _aware(cd.get("publish_at"))

    article: Article = form.save(commit=False)
    
    ai_path = (request.POST.get("ai_image_path") or "").strip()
    if ai_path and not request.FILES.get("cover_image"):
        try:
            with default_storage.open(ai_path, "rb") as fh:
                base = os.path.basename(ai_path)
                # save=False because we will save the article later
                article.cover_image.save(base, File(fh), save=False)
        except Exception as e:
            # optional: messages.warning(request, f"Could not attach AI image: {e}")
            pass

    # Non-staff lock
    if not (request.user.is_staff or request.user.is_superuser):
        my_author = get_user_author(request.user)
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
            return render(
                request,
                "authors/forms/create-and-edit-article-form.html",
                {
                    "form": form,
                    "user_display": user_display,
                    "acting_author": acting_author,
                    "is_edit": False,
                    "action_url": action_url,
                    "hx_enabled": False,
                },
            )
        article.publish_at = publish_at
        article.published  = False
    else:
        article.publish_at = timezone.now()
        article.published  = True

    article.save()
    form.save_m2m()

    if article.published and article.social_media_push and not article.social_pushed:
        transaction.on_commit(lambda: push_social_for_article(article))

    # Flash with link
    if article.published:
        url = reverse("articles:article_page", kwargs={"slug": article.slug})
        link_label = "View live"
        verb = "published"
    else:
        url = reverse("articles:preview_article", kwargs={"slug": article.slug})
        link_label = "Preview"
        verb = "created"

    # Optional: trim very long titles for the flash
    title = Truncator(article.title or "Untitled").chars(80)

    # Flash with title + link
    messages.success(
        request,
        format_html('✅ Article {}: “{}”. <a href="{}" target="_blank" rel="noopener" class="ms-4 text-muted">{}</a>',
            verb, title, url, link_label)
    )

    raw_next = request.POST.get("next") or request.GET.get("next")
    if raw_next and url_has_allowed_host_and_scheme(raw_next, allowed_hosts={request.get_host()}):
        next_url = raw_next
    else:
        next_url = reverse("staff_portal:dashboard") if (request.user.is_staff or request.user.is_superuser) \
                else reverse("authors:dashboard")

    # HTMX-aware redirect (works if you later enable hx on the form)
    if request.headers.get("HX-Request"):
        resp = HttpResponse(status=204)
        resp["HX-Redirect"] = next_url
        return resp

    # Normal redirect
    return redirect(next_url)

# ───────── Edit article ─────────
@login_required
@require_http_methods(["GET", "POST"])
def author_article_edit(request: HttpRequest, pk: int) -> HttpResponse:
    author_or_redirect = _author_only_or_login(request)
    if not isinstance(author_or_redirect, Author):
        return author_or_redirect
    my_author = author_or_redirect

    if request.user.is_staff or request.user.is_superuser:
        article = get_object_or_404(Article, pk=pk)
    else:
        article = get_object_or_404(Article, pk=pk, author=my_author)

    prev_published = article.published
    prev_publish_at = article.publish_at

    def display_user(u):
        return (u.get_full_name() or u.get_username()).strip()

    user_display = display_user(request.user)
    action_url = reverse("authors:edit-article", kwargs={"pk": article.pk})
    acting_author = article.author

    if request.method == "GET":
        form = ArticleAuthorForm(instance=article, user=request.user)
        return render(
            request,
            "authors/forms/create-and-edit-article-form.html",
            {
                "form": form,
                "user_display": user_display,
                "acting_author": acting_author,
                "is_edit": True,
                "action_url": action_url,
                "object": article,
                "article": article,
                "hx_enabled": False,
                "image_styles": _image_styles(),
            },
        )

    # --- POST ---
    post_data = request.POST
    if not (request.user.is_staff or request.user.is_superuser):
        post_data = request.POST.copy()
        if not post_data.get("author"):
            post_data["author"] = str(my_author.pk)

    form = ArticleAuthorForm(post_data, request.FILES, instance=article, user=request.user)
    if not form.is_valid():
        return render(
            request,
            "authors/forms/create-and-edit-article-form.html",
            {
                "form": form,
                "user_display": user_display,
                "acting_author": acting_author,
                "is_edit": True,
                "action_url": action_url,
                "object": article,
                "article": article,
                "hx_enabled": False,
                "image_styles": _image_styles(),
            },
        )

    cd = form.cleaned_data
    publish_mode = cd.get("publish_mode")  # "keep" | "now" | "schedule"
    publish_at = _aware(cd.get("publish_at"))

    obj: Article = form.save(commit=False)

    # attach AI image if provided, else keep existing
    ai_path = (request.POST.get("ai_image_path") or "").strip()
    if ai_path and not request.FILES.get("cover_image"):
        try:
            with default_storage.open(ai_path, "rb") as fh:
                base = os.path.basename(ai_path)
                obj.cover_image.save(base, File(fh), save=False)
        except Exception:
            pass

    # lock for non-staff
    if not (request.user.is_staff or request.user.is_superuser):
        obj.author = my_author
        if getattr(my_author, "rank", "") == "external":
            sponsor = Disclaimer.objects.filter(label__icontains="sponsor").first()
            if sponsor:
                obj.disclaimer = sponsor

    if not obj.slug:
        obj.slug = _unique_slug(obj.title)

    # ---------- publish-state logic ----------
    # Default: keep the previous state
    obj.published = prev_published
    obj.publish_at = prev_publish_at

    if publish_mode == "schedule":
        if not publish_at:
            form.add_error("publish_at", "Select a date/time for scheduled publish.")
            return render(
                request,
                "authors/forms/create-and-edit-article-form.html",
                {
                    "form": form,
                    "user_display": user_display,
                    "acting_author": acting_author,
                    "is_edit": True,
                    "action_url": action_url,
                    "object": article,
                    "article": article,
                    "hx_enabled": False,
                    "image_styles": _image_styles(),
                },
            )
        obj.published = False           # scheduled = not live yet
        obj.publish_at = publish_at

    elif publish_mode == "now":
        if not prev_published:
            obj.published = True
            obj.publish_at = timezone.now()
        else:
            # already live → keep original timestamp
            obj.published = True
            obj.publish_at = prev_publish_at
    # if "keep" or missing: do nothing (already set above)
    # -----------------------------------------

    obj.save()
    form.save_m2m()

    verb = "updated"
    link_label = "View live" if obj.published else "Preview"
    url = reverse(
        "articles:article_page" if obj.published else "articles:preview_article",
        kwargs={"slug": obj.slug},
    )
    title = Truncator(obj.title or "Untitled").chars(80)
    messages.info(
        request,
        format_html(
            '✅ Article {}: “{}”. <a href="{}" target="_blank" rel="noopener" class="text-muted ms-2">{}</a>',
            verb,
            title,
            url,
            link_label,
        ),
    )

    return redirect(
        "staff_portal:dashboard" if (request.user.is_staff or request.user.is_superuser) else "authors:dashboard"
    )


# ───────── Dashboard ─────────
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
        "form_media": ArticleDraftForm().media,
    }
    return render(request, "authors/dashboard/dashboard.html", ctx)

# ───────── author article list  ─────────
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
            return render(request, "authors/dashboard/_articles_table_fragment.html", ctx)
        if fragment == "widget":
            return render(request, "authors/dashboard/_articles_widget.html", ctx)

    return render(request, "authors/dashboard/articles_page.html", ctx)

# ───────── Edit author page ─────────
@login_required
@require_http_methods(["GET", "POST"])
def author_edit(request: HttpRequest, pk: int | None = None) -> HttpResponse:
    """
    - Staff/superuser: may edit any author (by pk) or their own if pk omitted.
    - Non-staff: may only edit their own Author profile; cannot see/edit rank.
    Renders a partial for HTMX, or a full page if not HTMX.
    """
    # who are we editing?
    my_author = getattr(request.user, "author_profile", None)
    if request.user.is_staff or request.user.is_superuser:
        author = get_object_or_404(Author, pk=pk) if pk else my_author
    else:
        # non-staff can only edit themselves
        if pk and (not my_author or my_author.pk != pk):
            return HttpResponseForbidden("You cannot edit this author.")
        author = my_author

    if not author:
        return HttpResponseForbidden("No author profile available to edit.")

    def display_user(u): return (u.get_full_name() or u.get_username()).strip()
    user_display = display_user(request.user)

    if request.method == "GET":
        form = AuthorEditForm(instance=author, user=request.user)
        ctx = {"form": form, "object": author, "user_display": user_display}
        # HTMX fragment vs full page
        template = "authors/forms/_author_edit_form.html" if request.headers.get("HX-Request") else "authors/author_edit_page.html"
        return render(request, template, ctx)

    # POST
    form = AuthorEditForm(request.POST, request.FILES, instance=author, user=request.user)

    if not form.is_valid():
        ctx = {"form": form, "object": author, "user_display": user_display}
        template = "authors/forms/_author_edit_form.html" if request.headers.get("HX-Request") else "authors/author_edit_page.html"
        return render(request, template, ctx)

    # Non-staff cannot change rank even if they hack a POST
    if not (request.user.is_staff or request.user.is_superuser):
        form.instance.rank = author.rank

    form.save()

    messages.info(request, "✅ Author profile updated.")

    if request.headers.get("HX-Request"):
        # Re-render the form area with the success flash visible
        ctx = {"form": AuthorEditForm(instance=author, user=request.user), "object": author, "user_display": user_display}
        return render(request, "authors/forms/_author_edit_form.html", ctx)

    return redirect("authors:dashboard")


@login_required
@require_http_methods(["POST", "DELETE"])
def delete_article(request, pk):
    article = get_object_or_404(Article, pk=pk)

    # Optional permission check
    if request.user != article.author.user and not request.user.is_staff:
        return HttpResponseForbidden("Not allowed.")

    title = article.title
    article.delete()

    messages.error(request, f"✅ Article “{title}” was deleted.")

    # Redirect based on role
    if request.user.is_staff:
        redirect_url = reverse("staff_portal:dashboard")
    else:
        redirect_url = reverse("authors:dashboard")

    # HTMX support
    if request.headers.get("HX-Request"):
        resp = HttpResponse(status=204)
        resp["HX-Redirect"] = redirect_url
        return resp

    return redirect(redirect_url)


def _next_unique_slug(base: str, *, exclude_pk=None, max_len: int = 200) -> str:
    base = (slugify(base) or "untitled")[:max_len]
    slug = base
    i = 2
    qs = Article.objects.all()
    if exclude_pk:
        qs = qs.exclude(pk=exclude_pk)
    while qs.filter(slug=slug).exists():
        suffix = f"-{i}"
        slug = f"{base[:max_len - len(suffix)]}{suffix}"
        i += 1
    return slug

@login_required
def check_slug(request):
    raw = request.GET.get("slug", "") or ""
    exclude = request.GET.get("exclude") or None  # current article id on edit
    normalized = slugify(raw)

    taken = False
    suggestion = ""
    if normalized:
        qs = Article.objects.all()
        if exclude:
            qs = qs.exclude(pk=exclude)
        taken = qs.filter(slug=normalized).exists()
        if taken:
            suggestion = _next_unique_slug(normalized, exclude_pk=exclude)

    html = render_to_string("authors/_slug_check.html", {
        "raw": raw,
        "slug": normalized,
        "taken": taken,
        "suggestion": suggestion,
    })
    return HttpResponse(html) 


def _ext_from_content_type(content_type: str) -> str:
    """
    Map content-type to a safe file extension.
    Default to .png if unknown.
    """
    if not content_type:
        return ".png"
    content_type = content_type.lower()
    if "jpeg" in content_type or "jpg" in content_type:
        return ".jpg"
    if "png" in content_type:
        return ".png"
    if "webp" in content_type:
        return ".webp"
    # fallback
    return ".png"


@login_required
@require_POST
def generate_ai_image(request):
    prompt   = (request.POST.get("prompt") or "").strip()
    style_id = (request.POST.get("style") or "").strip()
    size     = (request.POST.get("size") or "1792x1024").strip()

    if not prompt:
        return HttpResponseBadRequest("Missing prompt")

    # Convert style_id to int if possible (your core expects Optional[int])
    try:
        style_id_int = int(style_id) if style_id else None
    except ValueError:
        style_id_int = None

    # 1) Ask your engine to generate an image and return a URL
    image_url = generate_image(
        user_prompt=prompt,
        size=size,
        style_id=style_id_int,
        prefix=None,  
    )
    if not image_url:
        return HttpResponseBadRequest("Image generator returned no URL")

    # 2) Download the image bytes from the returned URL
    try:
        req = urllib.request.Request(image_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            content_type = resp.headers.get("Content-Type", "")
            data = resp.read()
    except Exception as e:
        return HttpResponseBadRequest(f"Failed to fetch generated image: {e}")

    if not data:
        return HttpResponseBadRequest("Empty image from generator URL")

    # Pick a file extension from content-type or URL
    ext = _ext_from_content_type(content_type)
    if ext == ".png":
        # try to guess from URL if content-type was generic
        guessed = mimetypes.guess_extension(mimetypes.guess_type(image_url)[0] or "")
        if guessed:
            ext = guessed

    # 3) Save to your default storage so it’s fetchable by the browser
    filename   = f"ai_previews/{timezone.now():%Y/%m/%d}/{uuid.uuid4().hex}{ext}"
    saved_path = default_storage.save(filename, ContentFile(data))
    saved_url  = default_storage.url(saved_path)
    img_name   = saved_path.split("/")[-1]

    # 4) Return the preview partial (unchanged contract with your front-end)
    html = render_to_string(
        "authors/partials/ai_image_result.html",
        {
            "image_url": saved_url,    
            "image_name": img_name,
            "prompt": prompt,
            "saved_path": saved_path,
           
        },
        request=request,
    )
    return HttpResponse(html)


# ───────── Public author page ─────────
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
