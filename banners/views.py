# apps/banners/views.py
from functools import wraps
import json
from django.utils import timezone
from django.conf import settings
from django.contrib.admin.views.decorators import staff_member_required
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.http import (
    HttpResponse,
    HttpResponseNotFound,
    HttpResponseRedirect,
)
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_http_methods

from .forms import BannerCreateForm
from .models import Banner
from .services import sweep_banner_status
from django.db.models import Q, Sum, IntegerField, Case, When, Value
from django.db.models.functions import Coalesce
from django.db.models import DateTimeField

def staff_or_hx_redirect(view):
    @wraps(view)
    @staff_member_required(login_url="login")
    def _wrapped(request, *args, **kwargs):
        # if not authenticated, staff_member_required already handled it
        return view(request, *args, **kwargs)

    return _wrapped


def click_redirect(request, banner_id: int):
    b = get_object_or_404(Banner, pk=banner_id, active=True)
    if not b.link_url:
        return HttpResponseNotFound("No link configured for this banner.")
    b.bump_click()
    return HttpResponseRedirect(b.link_url)


# -------- helpers
def _build_banner_context(request):
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()
    sort = request.GET.get("sort", "active_first").strip()
    page = request.GET.get("page", 1)

    banners = Banner.objects.all()

    if q:
        banners = banners.filter(
            Q(name__icontains=q)
            | Q(position__icontains=q)
            | Q(creative_type__icontains=q)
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
        # Active first, then inactives that have an end date, then inactives without end date.
        # Within each group: earlier ends_at first; tie-break by newest created.
        banners = banners.annotate(
            ends_is_null=Case(
                When(ends_at__isnull=True, then=Value(1)),  # 0 = has date, 1 = no date
                default=Value(0),
                output_field=IntegerField(),
            )
        ).order_by(
            "-active",      # active first
            "ends_is_null", # has end date (0) before no end date (1)
            "ends_at",      # earliest end date first
            "-created_at",  # newest as tiebreaker
        )

    paginator = Paginator(banners, 8)
    page_obj = paginator.get_page(page)

    return {
        "banners": page_obj.object_list,
        "page_obj": page_obj,
        "current_q": q,
        "current_status": status,
        "current_sort": sort,
        "push_url": "false",
    }


def _feature_stats():
    return {
        "active_banners": Banner.objects.filter(active=True).count(),
        "total_banners": Banner.objects.count(),
        "impr_today_total": Banner.objects.aggregate(s=Sum("impressions_today"))["s"] or 0,
        "clicks_total": Banner.objects.aggregate(s=Sum("clicks"))["s"] or 0,
    }


# -------- dashboard & partials
@staff_member_required(login_url="login")
def dashboard(request):
    sweep_banner_status()
    return render(request, "banners/banner-dashboard.html")


@staff_member_required(login_url="login")
def feature_panel(request):
    sweep_banner_status()
    ctx = _feature_stats()
    ctx["server_now"] = timezone.localtime(timezone.now())
    ctx["server_tz"]  = getattr(settings, "TIME_ZONE", "UTC")
    return render(request, "banners/partials/_feature_panel.html", ctx)


@staff_member_required(login_url="login")
def banner_list(request):
    sweep_banner_status()
    ctx = _build_banner_context(request)
    return render(request, "banners/partials/_banner_table.html", ctx)


# -------- create
@staff_member_required(login_url="login")
@require_http_methods(["GET", "POST"])
def create_banner(request):
    if request.method == "POST":
        form = BannerCreateForm(request.POST, request.FILES)
        if form.is_valid():
            banner = form.save()
            resp = render(
                request,
                "banners/partials/_create_success.html",
                {"banner": banner},
            )
            # refresh KPI + list
            resp["HX-Trigger"] = json.dumps({"bannersChanged": True})
            return resp
        return render(request, "banners/partials/_create_form.html", {"form": form})

    # GET
    form = BannerCreateForm()
    return render(request, "banners/partials/_create_form.html", {"form": form})


# -------- edit
@staff_member_required(login_url="login")
@require_http_methods(["GET", "POST"])
def edit_banner(request, pk: int):
    b = get_object_or_404(Banner, pk=pk)
    if request.method == "POST":
        form = BannerCreateForm(request.POST, request.FILES, instance=b)
        if form.is_valid():
            banner = form.save()
            resp = render(
                request,
                "banners/partials/_edit_success.html",
                {"banner": banner},
            )
            resp["HX-Trigger"] = json.dumps({"bannersChanged": True})
            return resp
        return render(
            request,
            "banners/partials/_edit_form.html",
            {"form": form, "banner": b},
        )

    # GET
    form = BannerCreateForm(instance=b)
    return render(
        request,
        "banners/partials/_edit_form.html",
        {"form": form, "banner": b},
    )


# -------- delete
@staff_member_required(login_url="login")
@require_http_methods(["POST"])
def delete_banner(request, pk: int):
    b = get_object_or_404(Banner, pk=pk)
    b.delete()
    # simple tiny fragment that also closes the edit panel
    resp = HttpResponse(
        '<div class="alert alert-danger mb-3 alert-dismissible fade show" role="alert">'
        "Banner deleted. "
        '<button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>'
        "</div>"
    )
    resp["HX-Trigger"] = json.dumps(
        {"bannersChanged": True, "close-edit-panel": True}
    )
    return resp
