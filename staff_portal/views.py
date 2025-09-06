from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import permission_required
from django.core.paginator import Paginator
from django.shortcuts import render
from django.db.models import Q

from authors.models import Author
from articles.models import Article, Category
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.http import HttpRequest, HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, render
from django.utils.html import format_html
from authors.models import Author


User = get_user_model()
HTMX_HEADER = "HX-Request"
# constants
HTMX_REQUEST  = "HX-Request"
HTMX_BOOSTED  = "HX-Boosted"

def wants_fragment(request) -> bool:
    """Return True only for in-page HTMX swaps, not boosted navigations."""
    return request.headers.get(HTMX_REQUEST) and not request.headers.get(HTMX_BOOSTED)


# ───────── Staff Dashboard ─────────
@staff_member_required(login_url="login")
def dashboard(request):
    now = timezone.now()
    ctx = {
        "authors_count": Author.objects.count(),
        "users_count": User.objects.count(),
        "staff_count": User.objects.filter(is_staff=True).count(),
        "superusers_count": User.objects.filter(is_superuser=True).count(),
        "articles_total": Article.objects.count(),
        "articles_published": Article.objects.filter(published=True).count(),
        "articles_scheduled": Article.objects.filter(published=False, publish_at__gt=now).count(),
    }
    return render(request, "staff_portal/staff-portal-dashboard.html", ctx)


# ───────── AUTHORS List (own page) ─────────
@staff_member_required(login_url="login")
@permission_required("authors.view_author", raise_exception=True)
def authors_list(request: HttpRequest) -> HttpResponse:
    q     = (request.GET.get("q") or "").strip()
    rank  = (request.GET.get("rank") or "").strip()
    page  = request.GET.get("page", 1)
    push  = request.GET.get("push_url", "false")

    qs = (
        Author.objects
        .select_related("user")
        .annotate(articles_count=Count("article", distinct=True))
        .order_by("name")
    )

    if q:
        qs = qs.filter(
            Q(name__icontains=q) |
            Q(email__icontains=q) |
            Q(user__username__icontains=q)
        )
    if rank:
        qs = qs.filter(rank=rank)

    paginator = Paginator(qs, 10)
    page_obj  = paginator.get_page(page)

    ctx = {
        "authors": page_obj.object_list,
        "page_obj": page_obj,
        "paginator": paginator,
        "current_q": q,
        "current_rank": rank,
        "ranks": Author.RANK_CHOICES,
        "push_url": push,
    }

    if wants_fragment(request):
        # in-page update (filters, pagination, click author) → fragment
        return render(request, "staff_portal/partials/authors_table.html", ctx)

    # direct navigation or Back/Forward (boosted) → full page
    return render(request, "staff_portal/pages/authors_page.html", ctx)


@staff_member_required(login_url="login")
@permission_required("authors.view_author", raise_exception=True)
def author_card(request: HttpRequest, pk: int) -> HttpResponse:
    a = get_object_or_404(
        Author.objects.select_related("user").annotate(
            articles_total=Count("article"),
            articles_pub=Count("article", filter=Q(article__published=True)),
        ),
        pk=pk
    )
    latest = Article.objects.filter(author=a).order_by("-publish_at", "-created_at")[:5]
    return render(request, "staff_portal/partials/author_card.html", {"a": a, "latest": latest})

# ───────── USERS List its own page ─────────
@staff_member_required(login_url="login")
@permission_required("auth.view_user", raise_exception=True)
def users_list(request: HttpRequest) -> HttpResponse:
    q    = (request.GET.get("q") or "").strip()
    role = (request.GET.get("role") or "").strip()  # "", "staff", "super", "active", "inactive"
    page = request.GET.get("page", 1)
    push = request.GET.get("push_url", "false")

    qs = User.objects.select_related("author_profile").order_by("username")

    if q:
        qs = qs.filter(
            Q(username__icontains=q) |
            Q(email__icontains=q) |
            Q(first_name__icontains=q) |
            Q(last_name__icontains=q) |
            Q(author_profile__name__icontains=q)
        )

    if role == "staff":
        qs = qs.filter(is_staff=True)
    elif role == "super":
        qs = qs.filter(is_superuser=True)
    elif role == "active":
        qs = qs.filter(is_active=True)
    elif role == "inactive":
        qs = qs.filter(is_active=False)

    paginator = Paginator(qs, 10)
    page_obj  = paginator.get_page(page)

    ctx = {
        "users": page_obj.object_list,
        "page_obj": page_obj,
        "paginator": paginator,
        "current_q": q,
        "current_role": role,
        "push_url": push,
    }

    if wants_fragment(request):
        return render(request, "staff_portal/partials/users_table.html", ctx)

    return render(request, "staff_portal/pages/users_page.html", ctx)


@staff_member_required(login_url="login")
@permission_required("auth.view_user", raise_exception=True)
def user_card(request: HttpRequest, pk: int) -> HttpResponse:
    u = get_object_or_404(User.objects.select_related("author_profile"), pk=pk)

    # Article stats if this user has an Author profile
    articles_total = articles_pub = 0
    latest = []
    if getattr(u, "author_profile", None):
        a = u.author_profile
        base = Article.objects.filter(author=a)
        articles_total = base.count()
        articles_pub   = base.filter(published=True).count()
        latest         = base.order_by("-publish_at", "-created_at")[:5]

    ctx = {
        "u": u,
        "articles_total": articles_total,
        "articles_pub": articles_pub,
        "latest": latest,
    }
    return render(request, "staff_portal/partials/user_card.html", ctx)




@staff_member_required(login_url="login")
def toggle_staff(request: HttpRequest, pk: int) -> HttpResponse:
    """Superusers can toggle is_staff on a user. Returns HTMX trigger to refresh table."""
    if not request.user.is_superuser:
        return HttpResponseForbidden("Only superusers can change staff status.")

    u = get_object_or_404(User, pk=pk)
    u.is_staff = not u.is_staff
    u.save(update_fields=["is_staff"])

    # Tell HTMX containers to refresh
    resp = HttpResponse(status=204)
    resp["HX-Trigger"] = "refreshUsers"
    return resp



@staff_member_required(login_url="login")
@permission_required("articles.view_article", raise_exception=True)
def articles_list(request: HttpRequest) -> HttpResponse:
    """
    Staff portal > Articles table (filters + pagination).
    Returns the full 'articles box' when HTMX is used so #articles-box can be swapped in one shot.
    """
    # Filters
    q         = (request.GET.get("q") or "").strip()
    sort      = (request.GET.get("sort") or "newest").strip()             
    status    = (request.GET.get("status") or "").strip()                 
    author_id = (request.GET.get("author") or "").strip()
    cat_id    = (request.GET.get("category") or "").strip()
    page_no   = request.GET.get("page", 1)
    push_url  = request.GET.get("push_url", "false")

    qs = (
        Article.objects
        .select_related("author")
        .prefetch_related("categories")
    )

    # Search
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(author__name__icontains=q))

    # Status
    if status == "published":
        qs = qs.filter(published=True)
    elif status == "scheduled":
        qs = qs.filter(published=False, publish_at__isnull=False)

    # Author
    if author_id:
        qs = qs.filter(author_id=author_id)

    # Category
    if cat_id:
        qs = qs.filter(categories__id=cat_id)

    # Sort
    if sort == "oldest":
        qs = qs.order_by("publish_at", "created_at")
    else:  # newest
        qs = qs.order_by("-publish_at", "-created_at")

    paginator = Paginator(qs, 10)
    page_obj  = paginator.get_page(page_no)

    # Filter choice data
    authors = Author.objects.order_by("name").annotate(articles_count=Count("article"))
    categories = Category.objects.order_by("name")

    ctx = {
        "articles": page_obj.object_list,
        "page_obj": page_obj,
        "paginator": paginator,

        # current filter state (for form)
        "current_q": q,
        "current_sort": sort,
        "current_status": status,
        "current_author": author_id,
        "current_category": cat_id,

        "authors": authors,
        "categories": categories,

        # let caller control URL pushing
        "push_url": push_url,
    }

    # If HTMX, return the same wrapper fragment that includes the form + table + pager.
    if request.headers.get(HTMX_HEADER):
        return render(request, "staff_portal/sections/article-list.html", ctx)

    # Full page (if you have a page shell)
    return render(request, "staff_portal/articles_page.html", ctx)