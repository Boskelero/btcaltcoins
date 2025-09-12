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


# ───────────────────────────────────────────────────────────────────────
# Home page
# ───────────────────────────────────────────────────────────────────────
def home_page(request):
    now = timezone.now()

    # Feature & pinned (single items)
    first_article = (
        Article.objects.filter(published=True, is_featured=True)
        .select_related("author")
        .order_by("-publish_at")
        .first()
    )

    pinned_article = (
        Article.objects.filter(published=True, is_pinned=True, pinned_until__gt=now)
        .exclude(id=first_article.id if first_article else None)
        .select_related("author")
        .order_by("-publish_at")
        .first()
    )

    # Build the latest row (first excludes first/pinned)
    exclude_ids = [a.id for a in (first_article, pinned_article) if a]

    other_articles = (
        Article.objects.filter(published=True, is_featured=True)
        .exclude(id__in=exclude_ids)
        .select_related("author")
        .prefetch_related("categories")
        .only("id","slug","title","cover_image","publish_at","author__id","author__name")
        .order_by("-publish_at")
    )

    latest_news = (
        [pinned_article] + list(other_articles[:3]) if pinned_article else list(other_articles[:4])
    )

    # Main feed excludes everything already shown
    shown_ids = {a.id for a in ([first_article] + latest_news) if a}
    news_articles = (
        Article.objects.filter(published=True)
        .exclude(id__in=shown_ids)
        .select_related("author")
        .prefetch_related("categories")
        .only("id","slug","title","cover_image","publish_at","author__id","author__name")
        .order_by("-publish_at")
    )
    paginator = Paginator(news_articles, 4)
    page_obj = paginator.get_page(request.GET.get("page", 1))

    # Press releases (prefer slug if you have it)
    press_releases = (
        Article.objects.filter(published=True, categories__slug__iexact="press-release")
        .select_related("author")
        .prefetch_related("categories")
        .order_by("-publish_at")
        .distinct()[:5]
    )

    # Web3 or Altcoins (either; de-dupe)
    altcoins_web3 = (
        Article.objects.filter(published=True, categories__slug__in=["altcoins", "web3"])
        .select_related("author")
        .prefetch_related("categories")
        .order_by("-publish_at")
        .distinct()[:6]
    )

    # Finance or Business (either; de-dupe)
    finance_or_business = (
        Article.objects.filter(published=True, categories__slug__in=["finance", "business"])
        .select_related("author")
        .prefetch_related("categories")
        .order_by("-publish_at")
        .distinct()[:7]
    )

    context = {
        "first_article": first_article,
        "latest_news": latest_news,
        "press_releases": press_releases,
        "altcoins_web3": altcoins_web3,
        "finance_articles": finance_or_business,
        "news_articles": news_articles,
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
    # Pull the main article with relateds needed by the template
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
            # Track in session (no refresh needed unless you show the count immediately)
            seen.add(article.pk)
            request.session[SESSION_SEEN_KEY] = list(seen)

    # Web3 or Altcoins (either; de-dupe), exclude current article
    altcoins_web3 = (
        Article.objects.filter(
            published=True,
            categories__slug__in=["altcoins", "web3"],
        )
        .exclude(pk=article.pk)
        .select_related("author")
        .prefetch_related("categories")
        .only(  # trim columns for the cards
            "id", "slug", "title", "cover_image", "publish_at",
            "author__id", "author__name",
        )
        .order_by("-publish_at")
        .distinct()[:4]
    )

    # Latest news for sidebar, exclude current article
    latest_news = list(
        Article.objects.filter(published=True)
        .exclude(pk=article.pk)
        .select_related("author")
        .prefetch_related("categories")
        .only(
            "id", "slug", "title", "cover_image", "publish_at",
            "author__id", "author__name",
        )
        .order_by("-publish_at")[:3]
    )

    context = {
        "article": article,
        "latest_news": latest_news,
        "altcoins_web3": altcoins_web3,
        "email_subscribe_form": email_subscribe_form,
    }
    return render(request, "pages/article-page.html", context)


# ───────────────────────────────────────────────────────────────────────
# Preview (staff-only; prevents draft leakage)
# ───────────────────────────────────────────────────────────────────────
@staff_member_required(login_url="login")
def preview_article(request, slug):
    article = get_object_or_404(Article, slug=slug)
    if article.published:
        return redirect("articles:article_page", slug=slug)

    latest_news = Article.objects.filter(published=True).order_by("-publish_at")[:3]
    context = {
        "preview": True,
        "article": article,
        "latest_news": latest_news,
        "email_subscribe_form": email_subscribe_form,
    }
    return render(request, "pages/article-page.html", context)


# ───────────────────────────────────────────────────────────────────────
# Category (supports /category/a+b/)
# ───────────────────────────────────────────────────────────────────────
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

        combined_title = " & ".join([c.name for c in categories])

        context = {
            "categories_selected": categories,
            "combined_title": combined_title,
            "first_articles": first_articles,
            "page_obj": page_obj,
            "articles_count": all_articles.count(),
            "email_subscribe_form": email_subscribe_form,
            "is_multi_category": len(categories) > 1,
            "category": categories[0] if len(categories) == 1 else None,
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
            "article_set"  # Prefetch all articles related to each category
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
    altcoins = (
        Article.objects.filter(published=True, categories__slug__iexact="altcoins")
        .select_related("author")
        .prefetch_related("categories")
        .order_by("-publish_at")[:4]
    )

    context = {
        "email_subscribe_form": SimpleEmailForm(),  # ← from email_marketing
        "altcoins": altcoins,
    }
    return render(request, "pages/newsletter.html", context)
# ───────────────────────────────────────────────────────────────────────
# Email subscribe (escape errors to avoid XSS)
# ───────────────────────────────────────────────────────────────────────
# def subscribe_email(request):
#     if request.method != "POST":
#         return HttpResponseNotAllowed(["POST"])
#     if request.method == "POST":
#         form = SimpleEmailForm(request.POST)
#         if form.is_valid():
#             form.save()
#             return HttpResponse(
#                 '''
#                 <div id="form-messages" style="color:orange;">Thanks for becoming a member😘</div>
#                 <script>document.querySelector('.email_subscriber_form_container').remove();</script>
#                 '''
#             )
#         else:
#             error_messages = "".join(
#                 f'<div class="text-warning">{escape(error)}</div>'
#                 for field in form.errors
#                 for error in form.errors[field]
#             )
#             return HttpResponse(f'<div id="form-messages">{error_messages}</div>')
    

# ───────────────────────────────────────────────────────────────────────
# Search (trimmed query + pagination; HTMX partial supported)
# ───────────────────────────────────────────────────────────────────────
def search_articles(request):
    query = (request.GET.get("query") or "").strip()[:100]
    page_number = request.GET.get("page", 1)

    if len(query) >= 2:
        results = Article.objects.filter(title__icontains=query)
    else:
        results = Article.objects.none()

    paginator = Paginator(results, 10)
    page_obj = paginator.get_page(page_number)

    context = {
        "query": query,
        "page_obj": page_obj,
        "total_results": results.count(),  # 👈 Add this line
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
