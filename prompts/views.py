from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse, HttpResponseBadRequest

from .models import PromptTemplate

@login_required
def prompt_dashboard(request):
    # Uses Meta.ordering: ["category", "-updated_at"]
    base_prompts = PromptTemplate.objects.all()
    context = {"base_prompts": base_prompts}
    return render(request, "prompt-dashboard.html", context)

@login_required
def display_base_template(request, pk):
    template = get_object_or_404(PromptTemplate, pk=pk)
    return render(request, "prompts/prompt_card.html", {"template": template})

from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse, HttpResponseBadRequest
from .models import PromptTemplate

@login_required
@require_http_methods(["GET", "POST"])
def edit_base_template(request, pk):
    template = get_object_or_404(PromptTemplate, pk=pk)

    if request.method == "GET":
        # return the edit form
        return render(request, "prompts/prompt_card_form.html", {"template": template})

    # POST: save changes
    name = (request.POST.get("name") or "").strip()
    category = (request.POST.get("category") or "").strip()
    description = (request.POST.get("description") or "").strip()
    template_text = (request.POST.get("template_text") or "").strip()

    valid_categories = {c[0] for c in PromptTemplate.CATEGORY_CHOICES}
    if category not in valid_categories:
        return HttpResponseBadRequest("Invalid category.")

    template.name = name or template.name
    template.category = category
    template.description = description
    template.template_text = template_text
    template.save()

    # return display card after save
    return render(request, "prompts/prompt_card.html", {"template": template})


@login_required
@require_http_methods(["DELETE"])
def delete_base_template(request, pk):
    template = get_object_or_404(PromptTemplate, pk=pk)
    template.delete()
    return HttpResponse("")  # HTMX will remove the element on swap
