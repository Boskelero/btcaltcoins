# image_generator/views.py
from __future__ import annotations
from typing import Optional

from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.http import require_http_methods
from django.http import HttpRequest, HttpResponse, HttpResponseBadRequest
from django.shortcuts import render
from django.template.loader import render_to_string

from prompts.models import PromptTemplate
from .core.generator import generate_image


# ── Dashboard ──────────────────────────────────────────────────────────────
@staff_member_required(login_url="login")
def dashboard(request: HttpRequest) -> HttpResponse:
    image_prompts = (
        PromptTemplate.objects
        .filter(app="image", is_active=True)
        .order_by("category", "name")
    )
    return render(request, "image_generator/dashboard.html", {
        "image_prompts": image_prompts
    })


# ── Feature panel (HTMX fragment) ─────────────────────────────────────────
@staff_member_required(login_url="login")
def image_generator_feature_panel(request: HttpRequest) -> HttpResponse:
    total_prompts  = PromptTemplate.objects.filter(app="image").count()
    active_prompts = PromptTemplate.objects.filter(app="image", is_active=True).count()
    ctx = {"total_prompts": total_prompts, "active_prompts": active_prompts}
    return render(request, "image_generator/feature-panel.html", ctx)


# ── Generate (HTMX target) ────────────────────────────────────────────────
@staff_member_required(login_url="login")
@require_http_methods(["POST"])
def generate_view(request: HttpRequest) -> HttpResponse:
    """
    Accepts:
      - prompt (str, required)
      - size   (str, default 1792x1024)
    Includes active image prompts automatically.
    Renders partial: image_generator/partials/generated_image.html
    """
    user_prompt = (request.POST.get("prompt") or "").strip()
    size        = (request.POST.get("size") or "1792x1024").strip()

    if not user_prompt:
        return HttpResponseBadRequest("Prompt is required.")

    # Concatenate all active image prompts (style/guidelines)
    active_prompts = (
        PromptTemplate.objects
        .filter(app="image", is_active=True)
        .order_by("category", "name")
        .values_list("template_text", flat=True)
    )
    prefix = "\n\n".join(p.strip() for p in active_prompts if (p or "").strip())
    full_prompt = f"{prefix}\n\n{user_prompt}" if prefix else user_prompt

    image_url: Optional[str] = generate_image(full_prompt, size)

    ctx = {
        "image_url": image_url,
        "error": None if image_url else "❌ Failed to generate image. Please try again with a different prompt.",
        "warning": None,  # (reserved – no uploads/edits now)
    }
    html = render_to_string("image_generator/partials/generated_image.html", ctx, request=request)
    return HttpResponse(html)
