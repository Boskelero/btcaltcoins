from django.shortcuts import render, get_object_or_404
from django.http import HttpResponseNotFound, HttpResponseRedirect
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.contrib.admin.views.decorators import staff_member_required
from .models import Banner

# ───────── Click tracking ─────────
def click_redirect(request, banner_id: int):
    b = get_object_or_404(Banner, pk=banner_id, active=True)
    if not b.link_url:
        return HttpResponseNotFound("No link configured for this banner.")
    b.bump_click()
    return HttpResponseRedirect(b.link_url)

# ───────── helpers ─────────
def _build_banner_context(request):
    q      = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()              # "", "active", "inactive"
    sort   = request.GET.get("sort", "active_first").strip()    # active_first/newest/oldest/clicks/impressions
    page   = request.GET.get("page", 1)

    banners = Banner.objects.all()

    if q:
        banners = banners.filter(
            Q(name__icontains=q) |
            Q(position__icontains=q) |
            Q(creative_type__icontains=q)
        )

    if status == "active":
        banners = banners.filter(active=True)
    elif status == "inactive":
        banners = banners.filter(active=False)

    if sort == "newest":
        banners = banners.order_by("-created_at")
    elif sort == "oldest":
        banners = banners.order_by("created_at")
    elif sort == "clicks":
        banners = banners.order_by("-clicks", "-created_at")
    elif sort == "impressions":
        banners = banners.order_by("-impressions_today", "-impressions", "-created_at")
    else:
        banners = banners.order_by("-active", "-created_at")     # default: active first

    paginator = Paginator(banners, 6)
    page_obj  = paginator.get_page(page)

    return {
        "banners": page_obj.object_list,
        "page_obj": page_obj,
        "current_q": q,
        "current_status": status,
        "current_sort": sort,
        "push_url": "false",
    }


# ───────── Get Feature panel stats ─────────
def _feature_stats():
    return {
        "active_banners": Banner.objects.filter(active=True).count(),
        "total_banners": Banner.objects.count(),
        "impr_today_total": Banner.objects.aggregate(s=Sum("impressions_today"))["s"] or 0,
        "clicks_total": Banner.objects.aggregate(s=Sum("clicks"))["s"] or 0,
    }

# ───────── views ─────────
@staff_member_required(login_url="login")
def dashboard(request):
    return render(request, "banners/banner-dashboard.html")

# ───────── Render Feature panel stats ─────────
@staff_member_required(login_url="login")
def feature_panel(request):
    ctx = _feature_stats()
    return render(request, "banners/partials/_feature_panel.html", ctx)


# ───────── Paginator banner List ─────────
@staff_member_required(login_url="login")
def banner_list(request):
    ctx = _build_banner_context(request)
    return render(request, "banners/partials/_banner_table.html", ctx)
