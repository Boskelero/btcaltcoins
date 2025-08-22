from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse, HttpResponseBadRequest

from .models import PromptTemplate


@login_required
def prompt_dashboard(request):
    # Uses Meta.ordering on the model
    templates = PromptTemplate.objects.all()
    return render(request, "prompt-dashboard.html", {"base_prompts": templates})


@login_required
def display_base_template(request, pk):
    template = get_object_or_404(PromptTemplate, pk=pk)
    return render(request, "prompts/prompt_card.html", {"template": template})


@login_required
@require_http_methods(["GET", "POST"])
def edit_base_template(request, pk):
    template = get_object_or_404(PromptTemplate, pk=pk)

    if request.method == "GET":
        return render(
            request,
            "prompts/prompt_card_form.html",
            {
                "template": template,
                "category_choices": PromptTemplate.Category.choices,
                "app_choices": PromptTemplate.App.choices,
            },
        )

    # POST: save changes
    name           = (request.POST.get("name") or "").strip()
    app            = (request.POST.get("app") or template.app).strip()
    category       = (request.POST.get("category") or template.category).strip()
    slug           = (request.POST.get("slug") or template.slug or "").strip()
    system_preamble = (request.POST.get("system_preamble") or "").strip()
    template_text   = (request.POST.get("template_text") or "").strip()
    is_active       = request.POST.get("is_active") == "on"

    # optional numeric fields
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

    # assign
    if name:
        template.name = name
    template.app             = app
    template.category        = category
    template.slug            = slug or template.slug  # let model auto-generate if your save() does
    template.system_preamble = system_preamble
    template.template_text   = template_text
    template.temperature     = temperature
    template.max_tokens      = max_tokens
    template.is_active       = is_active
    template.save()

    # return display card after save
    return render(request, "prompts/prompt_card.html", {"template": template})


@login_required
@require_http_methods(["DELETE"])
def delete_base_template(request, pk):
    template = get_object_or_404(PromptTemplate, pk=pk)
    template.delete()
    return HttpResponse("")  # HTMX removes the element via swap
