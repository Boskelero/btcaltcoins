# email_marketing/views.py
import csv
from io import BytesIO
from datetime import datetime

from django.contrib.admin.views.decorators import staff_member_required
from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import (
    HttpRequest,
    HttpResponse,
    StreamingHttpResponse,
    HttpResponseNotAllowed,
)
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils.html import escape
from django.views.decorators.http import require_GET
from django.views.decorators.csrf import csrf_protect
from .models import Subscriber

HTMX_HEADER = "HX-Request"

# ===== hard cap to avoid accidental huge exports =====
MAX_EXPORT = 25_000
# =====================================================


# ─────────────────────── Dashboard ───────────────────────
@staff_member_required(login_url="login")
def dashboard(request: HttpRequest) -> HttpResponse:
    total_subs = Subscriber.objects.count()
    active_subs = Subscriber.objects.filter(is_active=True).count()
    inactive_subs = total_subs - active_subs

    emails_sent_this_month = 0
    stats = {
        "total_subscribers": total_subs,
        "active_subscribers": active_subs,
        "inactive_subscribers": inactive_subs,
        "emails_sent_this_month": emails_sent_this_month,
        "scheduled_campaigns": 0,
    }
    return render(request, "email_marketing/dashboard.html", {"stats": stats})


# ───────── Feature panel (HTMX fragment) ─────────
@staff_member_required(login_url="login")
@require_GET
def feature_panel(request: HttpRequest) -> HttpResponse:
    total_subs = Subscriber.objects.count()
    active_subs = Subscriber.objects.filter(is_active=True).count()
    inactive_subs = total_subs - active_subs

    panel_stats = {
        "total_subscribers": total_subs,
        "active_subscribers": active_subs,
        "inactive_subscribers": inactive_subs,
        "emails_sent": 0,
        "last_campaign": "—",
    }
    return render(
        request,
        "email_marketing/sections/feature_panel.html",
        {"stats": panel_stats},
    )


# ───────── Subscribers list (HTMX fragment) ─────────
@staff_member_required(login_url="login")
@require_GET
def paginated_subscriber_list(request: HttpRequest) -> HttpResponse:
    q = (request.GET.get("q") or "").strip()
    status = (request.GET.get("status") or "").strip()
    sort = (request.GET.get("sort") or "newest").strip()
    page = int(request.GET.get("page") or 1)
    push_url = (request.GET.get("push_url") or "false").lower() == "true"

    qs = Subscriber.objects.all()

    if q:
        qs = qs.filter(
            Q(email_address__icontains=q)
            | Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
        )

    if status == "active":
        qs = qs.filter(is_active=True)
    elif status == "inactive":
        qs = qs.filter(is_active=False)

    qs = qs.order_by("created_at", "pk") if sort == "oldest" else qs.order_by("-created_at", "-pk")

    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(page)

    context = {
        "subscribers": page_obj.object_list,
        "page_obj": page_obj,
        "current_q": q,
        "current_status": status,
        "current_sort": sort,
        "push_url": "true" if push_url else "false",
    }
    return render(request, "email_marketing/sections/subscriber-list.html", context)


# ───────── Public unsubscribe link ─────────
@csrf_protect
def unsubscribe(request: HttpRequest, token: str) -> HttpResponse:
    subscriber = get_object_or_404(Subscriber, unsubscribe_token=token)

    if request.method == "POST":
        if subscriber.is_active:
            subscriber.unsubscribe()
            message, status = "You have been unsubscribed successfully.", "success"
        else:
            message, status = "You are already unsubscribed.", "info"

        resp = render(
            request,
            "email_marketing/unsubscribe.html",
            {"message": message, "status": status, "subscriber": subscriber},
        )
    else:
        # GET: Show confirm page
        resp = render(
            request,
            "email_marketing/unsubscribe_confirm.html",
            {"subscriber": subscriber},
        )

    # Tell search engines not to index these pages
    resp["X-Robots-Tag"] = "noindex, nofollow, noarchive"
    return resp



# ───────── Helpers to build the base queryset consistently ─────────
def _filtered_subscriber_qs(q: str, status: str, sort: str):
    qs = Subscriber.objects.all()

    if q:
        qs = qs.filter(
            Q(email_address__icontains=q)
            | Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
        )

    if status == "active":
        qs = qs.filter(is_active=True)
    elif status == "inactive":
        qs = qs.filter(is_active=False)

    return qs.order_by("created_at", "pk") if sort == "oldest" else qs.order_by("-created_at", "-pk")


# ───────── CSV/XLSX export ─────────
class Echo:
    def write(self, value):
        return value


@staff_member_required(login_url="login")
@require_GET
def export_subscribers(request: HttpRequest) -> HttpResponse:
    """
    Export subscribers as CSV or XLSX.
    Query params: q, status, sort, limit, format
    """
    q = (request.GET.get("q") or "").strip()
    status = (request.GET.get("status") or "").strip()
    sort = (request.GET.get("sort") or "newest").strip()
    limit_raw = (request.GET.get("limit") or "").strip()
    fmt = (request.GET.get("format") or "csv").lower()

    qs = _filtered_subscriber_qs(q, status, sort)

    # ---------- limits ----------
    limit = int(limit_raw) if limit_raw.isdigit() else None
    cap = MAX_EXPORT if limit is None else min(limit, MAX_EXPORT)
    qs = qs[:cap]
    # ----------------------------

    # Map of category code -> label for CSV human-readable column
    CATEGORY_LABELS = dict(Subscriber.CATEGORY_CHOICES)

    headers = [
        "email_address",
        "first_name",
        "last_name",
        "category",
        "is_active",
        "consent_given",
        "created_at",
        "unsubscribed_at",
        "updated_at",
    ]

    if fmt == "xlsx":
        try:
            from openpyxl import Workbook
        except ImportError:
            fmt = "csv"

    if fmt == "xlsx":
        wb = Workbook()
        ws = wb.active
        ws.title = "Subscribers"
        ws.append(headers)

        for s in qs.iterator():
            ws.append([
                s.email_address,
                s.first_name,
                s.last_name,
                s.get_category_display(),  # human label
                "Yes" if s.is_active else "No",
                "Yes" if s.consent_given else "No",
                s.created_at.strftime("%Y-%m-%d %H:%M:%S") if s.created_at else "",
                s.unsubscribed_at.strftime("%Y-%m-%d %H:%M:%S") if s.unsubscribed_at else "",
                s.updated_at.strftime("%Y-%m-%d %H:%M:%S") if s.updated_at else "",
            ])

        buf = BytesIO()
        wb.save(buf)
        buf.seek(0)

        ts = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
        resp = HttpResponse(
            buf.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        resp["Content-Disposition"] = f'attachment; filename="subscribers-{ts}.xlsx"'
        return resp

    # Default CSV (streaming)
    writer = csv.writer(Echo())
    ts = datetime.utcnow().strftime("%Y%m%d-%H%M%S")

    def row_iter():
        yield writer.writerow(headers)
        values_qs = qs.values_list(
            "email_address",
            "first_name",
            "last_name",
            "category",           # code
            "is_active",
            "consent_given",
            "created_at",
            "unsubscribed_at",
            "updated_at",
        )
        for (
            email_address,
            first_name,
            last_name,
            category_code,
            is_active,
            consent_given,
            created_at,
            unsubscribed_at,
            updated_at,
        ) in values_qs.iterator():
            yield writer.writerow([
                email_address,
                first_name or "",
                last_name or "",
                CATEGORY_LABELS.get(category_code, category_code),  # human label
                "Yes" if is_active else "No",
                "Yes" if consent_given else "No",
                created_at.strftime("%Y-%m-%d %H:%M:%S") if created_at else "",
                unsubscribed_at.strftime("%Y-%m-%d %H:%M:%S") if unsubscribed_at else "",
                updated_at.strftime("%Y-%m-%d %H:%M:%S") if updated_at else "",
            ])

    resp = StreamingHttpResponse(row_iter(), content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="subscribers-{ts}.csv"'
    return resp


# ───────── Public subscribe (HTMX) ─────────
from .forms import SimpleEmailForm

def subscribe(request: HttpRequest) -> HttpResponse:
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    form = SimpleEmailForm(request.POST)
    if form.is_valid():
        # Hidden field from template or default to "newsletter"
        cat = request.POST.get("category", Subscriber.CATEGORY_NEWSLETTER)
        form.save(category=cat)
        return HttpResponse(
            '''
            <div id="form-messages" style="color:orange;">Thanks for becoming a member 😘</div>
            <script>
              const box = document.querySelector('.email_subscriber_form_container');
              if (box) box.remove();
            </script>
            ''',
            content_type="text/html",
        )

    error_html = "".join(
        f'<div class="text-warning">{escape(err)}</div>'
        for _, errors in form.errors.items()
        for err in errors
    )
    return HttpResponse(f'<div id="form-messages">{error_html}</div>', content_type="text/html")
