# prompts/views.py
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse, HttpResponseBadRequest
from django.core.paginator import Paginator
from django.db.models import Q
from django.db import IntegrityError
from django.template.loader import render_to_string
import json

from .models import PromptTemplate


# ───────────────────────── Helpers ─────────────────────────
def _trigger(resp, event_name="promptsChanged"):
    """Attach an HTMX client-side event to the response headers."""
    resp["HX-Trigger"] = event_name
    return resp


# ───────────────── Feature panel (header + stats) fragment ────────────────
@login_required
def prompt_feature_panel(request):
    total = PromptTemplate.objects.count()
    active = PromptTemplate.objects.filter(is_active=True).count()
    inactive = total - active
    ctx = {"total": total, "active": active, "inactive": inactive}
    return render(request, "prompts/prompt-feature-panel.html", ctx)


# ───────────────── Dashboard (shell page) ─────────────────
@login_required
def prompt_dashboard(request):
    """Full page; list loads via HTMX into #prompt-list-container."""
    return render(request, "prompt-dashboard.html", {})


# ───────────────── Paginated list (HTMX partial) ─────────────────
# prompts/views.py (only the two views below change)

@login_required
def prompt_dashboard(request):
    """Full page; list loads via HTMX into #prompt-list-container."""
    return render(
        request,
        "prompt-dashboard.html",
        {
            "category_choices": PromptTemplate.Category.choices,  # for the filter select
        },
    )


@login_required
def paginated_prompt_list(request):
    """
    HTMX partial: list of prompts with search + status filter + pagination.
    Query params:
      - q: search term
      - status: "active" | "inactive" | ""
      - category: one of PromptTemplate.Category values or ""
      - sort: "updated" (default) | "name" | "category"
      - page: page number
    """
    q         = (request.GET.get("q") or "").strip()
    status    = (request.GET.get("status") or "").strip()
    category  = (request.GET.get("category") or "").strip()
    sort      = (request.GET.get("sort") or "updated").strip()
    page_no   = request.GET.get("page", 1)

    qs = PromptTemplate.objects.all()

    # Search
    if q:
        qs = qs.filter(
            Q(name__icontains=q) |
            Q(template_text__icontains=q) |
            Q(system_preamble__icontains=q) |
            Q(slug__icontains=q)
        )

    # Status filter
    if status == "active":
        qs = qs.filter(is_active=True)
    elif status == "inactive":
        qs = qs.filter(is_active=False)

    # Category filter
    if category:
        qs = qs.filter(category=category)

    # Sorting
    if sort == "name":
        qs = qs.order_by("name", "-updated_at")
    elif sort == "category":
        # group by category, then by name for stable ordering
        qs = qs.order_by("category", "name")
    else:
        # default: newest first
        qs = qs.order_by("-updated_at")

    paginator = Paginator(qs, 6)
    page_obj  = paginator.get_page(page_no)

    ctx = {
        "templates": page_obj.object_list,
        "page_obj": page_obj,
        "paginator": paginator,
        "current_q": q,
        "current_status": status,
        "current_category": category,
        "current_sort": sort,
    }

    if request.headers.get("HX-Request"):
        return render(request, "prompts/prompt_list.html", ctx)

    return redirect("prompts:dashboard")


# ───────────────── Display a single card (read-only) ─────────────────
@login_required
def display_base_template(request, pk):
    template = get_object_or_404(PromptTemplate, pk=pk)
    return render(request, "prompts/prompt_card.html", {"template": template})


# ───────────────── Edit (GET form / POST save) ─────────────────
@login_required
@require_http_methods(["GET", "POST"])
def edit_base_template(request, pk):
    template = get_object_or_404(PromptTemplate, pk=pk)

    if request.method == "GET":
        return render(
            request,
            "prompts/forms/prompt_card_form.html",
            {
                "template": template,
                "category_choices": PromptTemplate.Category.choices,
                "app_choices": PromptTemplate.App.choices,
            },
        )

    # ---- POST: save ----
    name            = (request.POST.get("name") or "").strip()
    app             = (request.POST.get("app") or template.app).strip()
    category        = (request.POST.get("category") or template.category).strip()
    slug            = (request.POST.get("slug") or template.slug or "").strip()
    system_preamble = (request.POST.get("system_preamble") or "").strip()
    template_text   = (request.POST.get("template_text") or "").strip()
    is_active       = request.POST.get("is_active") == "on"

    def _to_float(val, default):
        try:
            return float(val)
        except (TypeError, ValueError):
            return default

    def _to_int(val, default):
        try:
            return int(val)
        except (TypeError, ValueError):
            return default

    temperature = _to_float(request.POST.get("temperature"), template.temperature)
    max_tokens  = _to_int(request.POST.get("max_tokens"), template.max_tokens)

    valid_cats = {c[0] for c in PromptTemplate.Category.choices}
    valid_apps = {a[0] for a in PromptTemplate.App.choices}
    if category not in valid_cats:
        return HttpResponseBadRequest("Invalid category.")
    if app not in valid_apps:
        return HttpResponseBadRequest("Invalid app.")

    if name:
        template.name = name
    template.app             = app
    template.category        = category
    template.slug            = slug or template.slug
    template.system_preamble = system_preamble
    template.template_text   = template_text
    template.temperature     = temperature
    template.max_tokens      = max_tokens
    template.is_active       = is_active
    template.save()

    # Return the updated card + an OOB flash banner; also trigger list/feature refresh
    card_html  = render_to_string("prompts/prompt_card.html", {"template": template}, request=request)
    flash_html = render_to_string(
        "prompts/_flash.html", {"msg": "Prompt saved.", "level": "success"}, request=request
    )
    resp = HttpResponse(card_html + flash_html)
    return _trigger(resp, "promptsChanged")


# ───────────────── Delete (HTMX) ─────────────────
@login_required
@require_http_methods(["DELETE"])
def delete_base_template(request, pk):
    tpl = get_object_or_404(PromptTemplate, pk=pk)
    card_id = f"base-template-{tpl.id}"

    try:
        tpl.delete()

        flash_html = render_to_string(
            "prompts/_flash.html",
            {"msg": "Prompt deleted.", "level": "success"},
            request=request,
        )

        # Remove the card from the DOM via OOB swap
        oob_delete = f'<div id="{card_id}" hx-swap-oob="delete"></div>'

        resp = HttpResponse(flash_html + oob_delete)
        return _trigger(resp, "promptsChanged")

    except Exception as e:
        flash_html = render_to_string(
            "prompts/_flash.html",
            {"msg": f"Delete failed: {e}", "level": "danger"},
            request=request,
        )
        return HttpResponse(flash_html, status=400)


# ───────────────── Create (GET form / POST create) ─────────────────
@login_required
@require_http_methods(["GET", "POST"])
def create_prompt(request):
    """
    GET  -> render blank create form
    POST -> create PromptTemplate and return:
            - OOB append of the new card into #prompt-grid (nice UX)
            - OOB flash into #prompt-flash
            - OOB “close form” by emptying #create-prompt-window
            - HX-Trigger 'promptsChanged' so list + feature panel re-fetch
    """
    if request.method == "GET":
        ctx = {
            "category_choices": PromptTemplate.Category.choices,
            "app_choices": PromptTemplate.App.choices,
            "errors": {},
            "initial": {
                "is_active": True,
                "temperature": 0.8,
                "max_tokens": 1200,
            },
        }
        return render(request, "prompts/forms/prompt_create_form.html", ctx)

    # POST
    errors = {}

    name            = (request.POST.get("name") or "").strip()
    app             = (request.POST.get("app") or PromptTemplate.App.CHATGPT).strip()
    category        = (request.POST.get("category") or PromptTemplate.Category.BASE).strip()
    slug            = (request.POST.get("slug") or "").strip()
    system_preamble = (request.POST.get("system_preamble") or "").strip()
    template_text   = (request.POST.get("template_text") or "").strip()
    model_hint      = (request.POST.get("model_hint") or "").strip()
    is_active       = request.POST.get("is_active") == "on"

    def _to_float(val, default):
        try:
            return float(val)
        except (TypeError, ValueError):
            return default

    def _to_int(val, default):
        try:
            return int(val)
        except (TypeError, ValueError):
            return default

    temperature = _to_float(request.POST.get("temperature"), 0.8)
    max_tokens  = _to_int(request.POST.get("max_tokens"), 1200)

    # variables (JSON)
    variables_raw = (request.POST.get("variables") or "").strip()
    variables = {}
    if variables_raw:
        try:
            variables = json.loads(variables_raw)
            if not isinstance(variables, dict):
                errors["variables"] = 'Variables must be a JSON object (e.g. {"key":"value"}).'
        except json.JSONDecodeError as e:
            errors["variables"] = f"Invalid JSON: {e}"

    # basic validation
    valid_cats = {c[0] for c in PromptTemplate.Category.choices}
    valid_apps = {a[0] for a in PromptTemplate.App.choices}
    if not name:
        errors["name"] = "Name is required."
    if not template_text:
        errors["template_text"] = "Template text is required."
    if app not in valid_apps:
        errors["app"] = "Invalid app."
    if category not in valid_cats:
        errors["category"] = "Invalid category."

    if errors:
        ctx = {
            "category_choices": PromptTemplate.Category.choices,
            "app_choices": PromptTemplate.App.choices,
            "errors": errors,
            "initial": {
                "name": name,
                "app": app,
                "category": category,
                "slug": slug,
                "system_preamble": system_preamble,
                "template_text": template_text,
                "model_hint": model_hint,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "is_active": is_active,
                "variables": variables_raw,
            },
        }
        return render(request, "prompts/forms/prompt_create_form.html", ctx)

    # Create
    try:
        obj = PromptTemplate.objects.create(
            name=name,
            app=app,
            category=category,
            slug=slug,  # may be empty; model.save() will auto-generate
            system_preamble=system_preamble,
            template_text=template_text,
            variables=variables or {},
            model_hint=model_hint,
            temperature=temperature,
            max_tokens=max_tokens,
            is_active=is_active,
            created_by=request.user if request.user.is_authenticated else None,
        )
    except IntegrityError:
        errors["slug"] = (
            "Slug is already used in this app & category. "
            "Leave blank to auto-generate or choose another."
        )
        ctx = {
            "category_choices": PromptTemplate.Category.choices,
            "app_choices": PromptTemplate.App.choices,
            "errors": errors,
            "initial": {
                "name": name,
                "app": app,
                "category": category,
                "slug": slug,
                "system_preamble": system_preamble,
                "template_text": template_text,
                "model_hint": model_hint,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "is_active": is_active,
                "variables": variables_raw,
            },
        }
        return render(request, "prompts/forms/prompt_create_form.html", ctx)

    # Success:
    #  - OOB append the new card into #prompt-grid for instant feedback
    #  - OOB flash
    #  - OOB clear/close the create form
    card_col_html   = render_to_string("prompts/_prompt_card_col.html", {"template": obj}, request=request)
    flash_html      = render_to_string("prompts/_flash.html", {"msg": "Prompt created.", "level": "success"}, request=request)
    close_form_html = render_to_string("prompts/_close_create_window.html", {}, request=request)

    oob_append = f'<div id="prompt-grid" hx-swap-oob="beforeend">{card_col_html}</div>'

    resp = HttpResponse(oob_append + flash_html + close_form_html)
    return _trigger(resp, "promptsChanged")
