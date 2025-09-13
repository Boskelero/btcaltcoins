# image_generator/views.py
from __future__ import annotations

import json
from typing import Optional

from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.http import HttpRequest, HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, render
from django.template.loader import render_to_string
from django.views.decorators.csrf import ensure_csrf_cookie, csrf_protect
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from django.views.generic import ListView, CreateView, UpdateView

from prompts.models import PromptTemplate
from .core.generator import generate_image
from .forms import ImageStyleForm
from .models import ImageStyle


# ── Helpers ───────────────────────────────────────────────────────────────
class StaffRequiredMixin(UserPassesTestMixin):
    def test_func(self) -> bool:
        return self.request.user.is_staff


def _render_with_message(request: HttpRequest, message: str, level: str = "success") -> HttpResponse:
    """Re-render styles list and attach a Bootstrap alert via HX-Trigger."""
    styles = ImageStyle.objects.order_by("order", "name")
    resp = render(request, "image_generator/partials/styles_panel.html", {"styles": styles})
    resp["HX-Trigger"] = json.dumps({
        "showMessage": {
            "html": render_to_string(
                "image_generator/partials/message.html",
                {"message": message, "level": level},
                request=request,
            )
        }
    })
    return resp


# Optional: if your model uses enum-like choices, prefer them for consistency.
# APP_IMAGE = PromptTemplate.App.IMAGE if you have it; else use "image".
APP_IMAGE = "image"

# Restrict sizes to safe presets your generator supports.
SIZE_WHITELIST = {"1024x1024", "1024x768", "768x1024", "1792x1024", "1024x1792"}


# ── Dashboard ─────────────────────────────────────────────────────────────
@ensure_csrf_cookie
@staff_member_required(login_url="login")
@require_GET
def dashboard(request: HttpRequest) -> HttpResponse:
    image_prompts = (
        PromptTemplate.objects
        .filter(app=APP_IMAGE, is_active=True)
        .order_by("category", "name")
    )
    styles = ImageStyle.objects.filter(is_active=True).order_by("order", "name")
    default_style = styles.filter(is_default=True).first()
    return render(
        request,
        "image_generator/dashboard.html",
        {"image_prompts": image_prompts, "styles": styles, "default_style": default_style},
    )


# ── Feature panel (HTMX fragment) ────────────────────────────────────────
@staff_member_required(login_url="login")
@require_GET
def image_generator_feature_panel(request: HttpRequest) -> HttpResponse:
    total_prompts  = PromptTemplate.objects.filter(app=APP_IMAGE).count()
    active_prompts = PromptTemplate.objects.filter(app=APP_IMAGE, is_active=True).count()
    total_styles   = ImageStyle.objects.count()
    active_styles  = ImageStyle.objects.filter(is_active=True).count()
    ctx = {
        "total_prompts": total_prompts,
        "active_prompts": active_prompts,
        "total_styles": total_styles,
        "active_styles": active_styles,
    }
    return render(request, "image_generator/feature-panel.html", ctx)


# ── Generate (HTMX target) ───────────────────────────────────────────────
@staff_member_required(login_url="login")
@require_http_methods(["POST"])
@csrf_protect
def generate_view(request: HttpRequest) -> HttpResponse:
    """
    Accepts:
      - prompt   (str, required)
      - size     (str, default 1792x1024; must be in SIZE_WHITELIST)
      - style_id (int, optional; must be an active style)
    Renders partial: image_generator/partials/generated_image.html
    """
    user_prompt = (request.POST.get("prompt") or "").strip()
    size        = (request.POST.get("size") or "1792x1024").strip()
    style_id    = (request.POST.get("style_id") or "").strip()

    if not user_prompt:
        return HttpResponseBadRequest("Prompt is required.")

    if size not in SIZE_WHITELIST:
        size = "1792x1024"  # fall back to a safe default

    style: Optional[ImageStyle] = None
    if style_id:
        try:
            style = ImageStyle.objects.get(pk=int(style_id), is_active=True)
        except (ValueError, ImageStyle.DoesNotExist):
            style = None  # ignore bad ids

    # Global prefix from active image PromptTemplates
    active_prompts = (
        PromptTemplate.objects
        .filter(app=APP_IMAGE, is_active=True)
        .order_by("category", "name")
        .values_list("template_text", flat=True)
    )
    prefix = "\n\n".join(p.strip() for p in active_prompts if (p or "").strip()) or None

    # Generate
    image_url: Optional[str] = None
    try:
        image_url = generate_image(
            user_prompt,
            size,
            style_id=style.id if style else None,
            prefix=prefix,
        )
    except Exception:
        # Don’t leak internal errors to the UI; log server-side if desired.
        image_url = None

    ctx = {
        "image_url": image_url,
        "error": None if image_url else "❌ Failed to generate image. Please try again with a different prompt.",
        "warning": None,
    }
    html = render_to_string("image_generator/partials/generated_image.html", ctx, request=request)
    return HttpResponse(html)


# ── Styles split-panel (HTMX partials) ───────────────────────────────────
class ImageStyleListPartial(LoginRequiredMixin, StaffRequiredMixin, ListView):
    model = ImageStyle
    context_object_name = "styles"
    template_name = "image_generator/partials/styles_panel.html"
    queryset = ImageStyle.objects.order_by("order", "name")





# image_generator/views.py
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect

class ImageStyleCreatePartial(LoginRequiredMixin, StaffRequiredMixin, CreateView):
    model = ImageStyle
    form_class = ImageStyleForm
    template_name = "image_generator/partials/forms/style_form.html"

    @method_decorator(csrf_protect)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        if not form.instance.created_by_id:
            form.instance.created_by = self.request.user
        form.save()
        return _render_with_message(self.request, f"Style '{form.instance.name}' added.", "success")


class ImageStyleUpdatePartial(LoginRequiredMixin, StaffRequiredMixin, UpdateView):
    model = ImageStyle
    form_class = ImageStyleForm
    template_name = "image_generator/partials/forms/style_form.html"

    @method_decorator(csrf_protect)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.save()
        return _render_with_message(self.request, f"Style '{form.instance.name}' updated.", "info")




@staff_member_required(login_url="login")
@require_POST
@csrf_protect
def style_delete_view(request: HttpRequest, pk: int) -> HttpResponse:
    style = get_object_or_404(ImageStyle, pk=pk)
    name = style.name
    style.delete()
    return _render_with_message(request, f"Style '{name}' deleted.", "danger")
