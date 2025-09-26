# ─── Django Core Imports ───────────────────────────────────────────────
import logging

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.paginator import Paginator
from django.db.models import Q, F
from django.db import transaction
from django.http import HttpResponse, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.html import escape
from django.utils.http import url_has_allowed_host_and_scheme

# ─── Third-Party Packages ──────────────────────────────────────────────
from taggit.models import Tag

# ─── Local App Imports ─────────────────────────────────────────────────
from email_marketing.forms import SimpleEmailForm
from articles.models import Article, Category

# ─── Module Globals ────────────────────────────────────────────────────
logger = logging.getLogger(__name__)
email_subscribe_form = SimpleEmailForm()
HTMX_HEADER = "HX-Request"


# ───────────────────────────────────────────────────────────────────────
# Theme toggle with safe redirect (no open redirect)
# ───────────────────────────────────────────────────────────────────────
def set_theme(request, theme):
    if theme in ["light", "dark"]:
        request.session["theme"] = theme
    next_url = request.META.get("HTTP_REFERER") or "/"
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        next_url = "/"
    return redirect(next_url)


def home_page(request):
    now = timezone.now()
    # Feature & pinned
    first_article = (
        Article.objects.filter(published=True, is_featured=True)
        .select_related("author")
        .order_by("-publish_at")
        .first()
    )

    pinned_article = (
        Article.objects.filter(published=True, is_pinned=True, pinned_until__gt=now)
        .select_related("author")
        .order_by("-publish_at")
        .first()
    )

    # Pool for “featured” tiles (exclude the pinned from the pool; we’ll place it as the big 4th)
    pool_qs = (
        Article.objects.filter(published=True, is_featured=True)
        .exclude(id=pinned_article.id if pinned_article else None)
        .select_related("author")
        .prefetch_related("categories")
        .only("id", "slug", "title", "cover_image", "publish_at", "author__id", "author__name")
        .order_by("-publish_at")
    )

    # We need up to 6 from the pool (+ the pinned makes the 7th)
    # If no pinned, we need 7 from the pool and the last one becomes big 4th.
    need = 6 if pinned_article else 7
    pool = list(pool_qs[:need])

    # Slice buckets
    top3 = pool[:3]                    # A: top row (3 with images)
    lower3 = pool[3:5]                 # C: 3 text-only rows
    big_article = pinned_article or (pool[5] if len(pool) > 5 else None)   # C: big 4th

    # ---- Press releases / other sections (unchanged) ----
    press_releases = (
        Article.objects.filter(published=True, is_featured=False, categories__slug__iexact="press-release")
        .select_related("author")
        .prefetch_related("categories")
        .order_by("-publish_at")
        .distinct()[:5]
    )

    altcoins_web3 = (
        Article.objects.filter(published=True, is_featured=False, categories__slug__in=["altcoins", "web3"])
        .select_related("author")
        .prefetch_related("categories")
        .order_by("-publish_at")
        .distinct()[:6]
    )

    finance_or_business = (
        Article.objects.filter(published=True, categories__slug__in=["finance", "business"])
        .select_related("author")
        .prefetch_related("categories")
        .order_by("-publish_at")
        .distinct()[:5]
    )
    # Exclude everything already shown in the top grid
    shown_ids = set(a.id for a in top3)
    shown_ids |= set(a.id for a in lower3)
    if big_article:
        shown_ids.add(big_article.id)

    shown_ids |= set(press_releases.values_list("id", flat=True))
    shown_ids |= set(altcoins_web3.values_list("id", flat=True))
    shown_ids |= set(finance_or_business.values_list("id", flat=True))

    more_to_read = (
        Article.objects.filter(published=True)
        .exclude(id__in=shown_ids)
        .select_related("author")
        .prefetch_related("categories")
        .only("id", "slug", "title", "cover_image", "publish_at", "author__id", "author__name")
        .order_by("-publish_at")
    )

    paginator = Paginator(more_to_read, 4)
    page_obj = paginator.get_page(request.GET.get("page", 1))
    
    print('finance_or_business ', finance_or_business)

    context = {
        "first_article": first_article,
        "top3": top3,
        "lower3": lower3,
        "big_article": big_article,     # <- use this in the template for the big 4th card
        "press_releases": press_releases,
        "altcoins_web3": altcoins_web3,
        "finance_articles": finance_or_business,
        "page_obj": page_obj,
        "email_subscribe_form": email_subscribe_form,
    }

    template = "cotton/article_list.html" if request.headers.get(HTMX_HEADER) else "pages/home-page.html"
    return render(request, template, context)




# ───────────────────────────────────────────────────────────────────────
# Article page (atomic visit counter + query optimizations)
# ───────────────────────────────────────────────────────────────────────
SESSION_SEEN_KEY = "seen_articles"  # session key for de-duping visits

def article_page(request, slug):
    # Main article
    article = (
        Article.objects
        .select_related("author")
        .prefetch_related("categories", "tags")
        .get(slug=slug, published=True)
    )

    # Increment visit counter once per session per article (GET only)
    if request.method == "GET":
        seen = set(request.session.get(SESSION_SEEN_KEY, []))
        if article.pk not in seen:
            with transaction.atomic():
                Article.objects.filter(pk=article.pk).update(visit_count=F("visit_count") + 1)
            seen.add(article.pk)
            request.session[SESSION_SEEN_KEY] = list(seen)

    # Sidebar: Featured articles only (exclude current)
    latest_news = list(
        Article.objects.filter(published=True, is_featured=True)
        .exclude(pk=article.pk)
        .select_related("author")
        .prefetch_related("categories")
        .only(
            "id", "slug", "title", "cover_image", "publish_at",
            "author__id", "author__name",
        )
        .order_by("-publish_at")[:3]
    )

    # Secondary list: ALL non-featured articles (exclude current)
    more_to_read = (
        Article.objects.filter(published=True, is_featured=False)
        .exclude(pk=article.pk)
        .select_related("author")
        .prefetch_related("categories")
        .only(
            "id", "slug", "title", "cover_image", "publish_at",
            "author__id", "author__name",
        )
        .order_by("-publish_at")
        .distinct()[:4]
    )

    context = {
        "article": article,
        "latest_news": latest_news,   # featured only
        "more_to_read": more_to_read,
        "email_subscribe_form": email_subscribe_form,
    }
    return render(request, "pages/article-page.html", context)


# ───────────────────────────────────────────────────────────────────────
# Preview 
# ───────────────────────────────────────────────────────────────────────
def preview_article(request, slug):
    article = get_object_or_404(Article, slug=slug)
    if article.published:
        return redirect("articles:article_page", slug=slug)

    # Featured articles only
    latest_news = (
        Article.objects.filter(published=True, is_featured=True)
        .select_related("author")
        .prefetch_related("categories")
        .order_by("-publish_at")[:3]
    )

    # All other published, non-featured articles
    more_to_read = (
        Article.objects.filter(published=True, is_featured=False)
        .select_related("author")
        .prefetch_related("categories")
        .order_by("-publish_at")[:4]
    )

    context = {
        "preview": True,
        "article": article,
        "latest_news": latest_news,
        "more_to_read": more_to_read,
        "email_subscribe_form": email_subscribe_form,
    }
    return render(request, "pages/article-page.html", context)



# ───────────────────────────────────────────────────────────────────────
# Category (supports /category/a+b/)
# ───────────────────────────────────────────────────────────────────────
from django.urls import reverse

def view_category(request, categoryValue):
    try:
        raw_slugs = [s.strip().lower() for s in categoryValue.split("+") if s.strip()]
        if not raw_slugs:
            messages.error(request, "Invalid category selection.")
            return redirect("articles:categories")

        categories = list(Category.objects.filter(slug__in=raw_slugs))
        if len(categories) != len(raw_slugs):
            missing = set(raw_slugs) - {c.slug for c in categories}
            messages.error(request, f"Unknown category: {', '.join(missing)}")
            return redirect("articles:categories")

        all_articles = (
            Article.objects.filter(published=True, categories__in=categories)
            .distinct()
            .order_by("-publish_at")
        )
        if not all_articles.exists():
            messages.info(request, "No articles found for the selected categories.")
            return redirect("articles:categories")

        first_articles = all_articles[:4]
        remaining_articles = all_articles[4:]
        paginator = Paginator(remaining_articles, 5)
        page_obj = paginator.get_page(request.GET.get("page", 1))

        is_multi = len(categories) > 1
        combined_title = " & ".join([c.name for c in categories]) if is_multi else None

        # Build canonical to match your route: /category/<path:categoryValue>/
        canonical_path = reverse("articles:category", kwargs={"categoryValue": "+".join(raw_slugs)})
        canonical_url = request.build_absolute_uri(canonical_path)

        context = {
            "categories_selected": categories,
            "combined_title": combined_title,
            "first_articles": first_articles,
            "page_obj": page_obj,
            "articles_count": all_articles.count(),
            "email_subscribe_form": email_subscribe_form,
            "is_multi_category": is_multi,
            "category": categories[0] if not is_multi else None,
            "canonical_url": canonical_url,
            "category_value": "+".join(raw_slugs),  # if you want it in the template
        }

        template = (
            "cotton/article_list.html"
            if request.headers.get(HTMX_HEADER)
            else "pages/category.html"
        )
        return render(request, template, context)

    except Exception:
        logger.exception("view_category failed")
        messages.error(request, "An unexpected error occurred.")
        return redirect("articles:home_page")





# ───────────────────────────────────────────────────────────────────────
# Categories list
# ───────────────────────────────────────────────────────────────────────
def view_categories(request):
    # All categories, sorted by name (adjust if you want another order)
    categories = (
        Category.objects
        .prefetch_related(
            "article_set" 
        )
        .order_by("name")
    )

    # Latest 3 news articles, with author and category data
    latest_news = (
        Article.objects.filter(published=True)
        .select_related("author")
        .prefetch_related("categories")
        .order_by("-publish_at")[:3]
    )

    context = {
        "categories": categories,
        "latest_news": latest_news,
        "email_subscribe_form": email_subscribe_form,
    }
    return render(request, "pages/categories.html", context)

# ───────────────────────────────────────────────────────────────────────
# Static pages
# ───────────────────────────────────────────────────────────────────────
def static_page(request, template_name):
    return render(
        request, template_name, {"email_subscribe_form": email_subscribe_form}
    )


# ───────────────────────────────────────────────────────────────────────
# Newsletter landing
# ───────────────────────────────────────────────────────────────────────
from email_marketing.forms import SimpleEmailForm
def subscribe_to_newsletter(request):
    articles = (
        Article.objects.filter(published=True)
        .select_related("author")
        .prefetch_related("categories")
        .order_by("-publish_at")[:4] 
    )

    context = {
        "email_subscribe_form": SimpleEmailForm(),
        "articles": articles,
    }
    return render(request, "pages/newsletter.html", context)


# ───────────────────────────────────────────────────────────────────────
# Search (trimmed query + pagination; HTMX partial supported)
# ───────────────────────────────────────────────────────────────────────
def search_articles(request):
    now = timezone.now()
    query = (request.GET.get("query") or "").strip()[:100]
    page_number = request.GET.get("page", 1)

    # Base: only public content
    base_qs = (
        Article.objects.filter(published=True, publish_at__lte=now)
        .select_related("author")
        .prefetch_related("categories")
        .only("id", "slug", "title", "cover_image", "publish_at", "author__id", "author__name")
        .order_by("-publish_at")
    )

    if len(query) >= 2:
        # Search in title (extend with more fields if you want)
        results = base_qs.filter(
            Q(title__icontains=query)
            # | Q(subtitle__icontains=query)
            # | Q(body__icontains=query)
        ).distinct()
    else:
        results = base_qs.none()

    paginator = Paginator(results, 10)
    page_obj = paginator.get_page(page_number)

    context = {
        "query": query,
        "page_obj": page_obj,
        # Avoids a second DB hit; uses paginator's cached count
        "total_results": page_obj.paginator.count,
        "email_subscribe_form": email_subscribe_form,
    }

    if request.headers.get(HTMX_HEADER):
        return render(request, "cotton/article_list.html", context)
    return render(request, "pages/search-page.html", context)

# ───────────────────────────────────────────────────────────────────────
# Tag page
# ───────────────────────────────────────────────────────────────────────
def view_tag(request, tag_value):
    try:
        # Tag is case-insensitive by slug
        tag = get_object_or_404(Tag, slug__iexact=tag_value)

        # Base queryset: published articles with this tag
        qs = (
            Article.objects.filter(published=True, tags=tag)
            .select_related("author")
            .prefetch_related("categories", "tags")
            .order_by("-publish_at")
        )

        total_count = qs.count()
        if total_count == 0:
            return redirect("articles:categories")

        # First 4 featured on top
        first_articles = list(qs[:4])  # list() so we do not re-hit DB later

        # Paginate the remainder
        remaining_qs = qs[4:]
        paginator = Paginator(remaining_qs, 5)
        page_number = request.GET.get("page", 1)
        page_obj = paginator.get_page(page_number)

        context = {
            "tag": tag,
            "first_articles": first_articles,
            "page_obj": page_obj,
            "articles_count": total_count,
            "email_subscribe_form": email_subscribe_form,
        }

        # HTMX partial vs full page
        template = (
            "cotton/article_list.html"
            if request.headers.get(HTMX_HEADER)
            else "pages/tag.html"
        )
        return render(request, template, context)

    except Exception:
        logger.exception("view_tag failed")
        messages.error(request, "An unexpected error occurred.")
        return redirect("articles:home_page")


# ───────────────────────────────────────────────────────────────────────
# Featured page (reuses category layout)
# ───────────────────────────────────────────────────────────────────────
def view_featured(request):
    try:
        # Base queryset: featured + published, with related data for templates
        qs = (
            Article.objects.filter(is_featured=True, published=True)
            .select_related("author")
            .prefetch_related("categories", "tags")
            .order_by("-publish_at")
        )

        total_count = qs.count()
        if total_count == 0:
            messages.warning(request, "No featured articles available.")
            return redirect("articles:home_page")

        # First block (top 4) + paginated remainder
        first_articles = list(qs[:4])  # list() to avoid re-evaluating the slice
        remaining_qs = qs[4:]

        paginator = Paginator(remaining_qs, 5)
        page_number = request.GET.get("page", 1)
        page_obj = paginator.get_page(page_number)

        context = {
            "combined_title": "Featured",
            "category": None,
            "is_multi_category": False,
            "first_articles": first_articles,
            "page_obj": page_obj,
            "articles_count": total_count,
            "email_subscribe_form": email_subscribe_form,
        }

        template = (
            "cotton/article_list.html"
            if request.headers.get(HTMX_HEADER)
            else "pages/category.html"
        )
        return render(request, template, context)

    except Exception:
        logger.exception("view_featured failed")
        messages.error(request, "An unexpected error occurred.")
        return redirect("articles:home_page")

# ───────────────────────────────────────────────────────────────────────
# Utility: lowercase slugify hook (used in settings)
# ───────────────────────────────────────────────────────────────────────
def slugify_lower(s: str) -> str:
    from django.utils.text import slugify

    return slugify(s).lower()
