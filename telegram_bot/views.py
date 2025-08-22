# telegram/views.py


from django.db.models import Count
from django.contrib.auth.decorators import user_passes_test
from django.shortcuts import get_object_or_404, render
from django.http import HttpResponseBadRequest
from django.views.decorators.http import require_http_methods

from telegram_bot.models import TelegramBot
from prompts.models import PromptTemplate


# ───────────────── Access control: staff OR superuser ─────────────────
def staff_or_super_required(viewfunc):
    return user_passes_test(
        lambda u: u.is_authenticated and (u.is_staff or u.is_superuser),
        login_url="login",
    )(viewfunc)


# ─────────────────────────── Dashboard ───────────────────────────
@staff_or_super_required
def dashboard(request):
    base_prompts = PromptTemplate.objects.filter(app="telegram")
    # Annotate with counts if you have related objects later (e.g., messages)
    bots = TelegramBot.objects.all().annotate(
        # example if you add related name "messages" later:
        # message_count=Count("messages", distinct=True)
    )
    print('base_prompts ', )
    ctx = {
        "total_bots": bots.count(),
        "bots": bots,
        "base_prompts":base_prompts,
    }
    return render(request, "telegram-dashboard.html", ctx)


# ───────────────────────── Bot details page ───────────────────────
@staff_or_super_required
def get_telegram_bot_details(request, bot_id: int):
    bot = get_object_or_404(TelegramBot, pk=bot_id)
    return render(request, "telegram/bot/bot-dashboard.html", {"bot": bot})


# ───────────────────────── Telegram base prompt ───────────────────────
# telegram/views.py
from django.contrib.auth.decorators import user_passes_test
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render
from django.db.models import Q
from django.http import HttpResponseBadRequest
import json

# CHANGE THIS if your model is in a different app
from prompts.models import PromptTemplate


def staff_or_super_required(viewfunc):
    return user_passes_test(
        lambda u: u.is_authenticated and (u.is_staff or u.is_superuser),
        login_url="login",
    )(viewfunc)


# ───────────────────── Telegram Base Prompts ─────────────────────

@staff_or_super_required
def base_prompts_list(request):
    """
    Minimal list for Telegram prompts (no search/pager).
    Optional ?cat=... to scope to a category.
    """
    cat = (request.GET.get("cat") or "").strip()
    qs = PromptTemplate.objects.filter(app="telegram")
    if cat:
        qs = qs.filter(category=cat)
    prompts = qs.order_by("category", "name", "-updated_at")
    ctx = {"prompts": prompts, "current_cat": cat}

    # If the list is loaded via HTMX, return just the list fragment
    if request.headers.get("HX-Request"):
        return render(request, "telegram/prompts/base_prompts_list.html", ctx)

    # Otherwise render a full page shell that loads the list via HTMX
    return render(request, "telegram/prompts/base_prompts_page.html", ctx)

@staff_or_super_required
@require_http_methods(["GET", "POST"])
def base_prompt_edit(request, pk: int):
    """
    GET  -> return the edit form (fragment)
    POST -> validate + save, then return the read-only card (fragment)
    """
    bp = get_object_or_404(PromptTemplate, pk=pk, app="telegram")

    if request.method == "GET":
        return render(
            request,
            "telegram/prompts/base_prompt_edit_form.html",
            {"bp": bp, "current_cat": request.GET.get("cat", "")},
        )

    # POST — pull fields safely and validate numbers
    name            = (request.POST.get("name") or "").strip()
    category        = (request.POST.get("category") or "").strip()
    system_preamble = request.POST.get("system_preamble") or ""
    template_text   = (request.POST.get("template_text") or "").strip()
    is_active       = request.POST.get("is_active") == "on"

    # numbers
    temp_raw       = request.POST.get("temperature", "")
    max_tokens_raw = request.POST.get("max_tokens", "")

    error = None
    try:
        temperature = float(temp_raw) if temp_raw != "" else bp.temperature
    except ValueError:
        error = "Temperature must be a number."

    if not error:
        try:
            max_tokens = int(max_tokens_raw) if max_tokens_raw != "" else bp.max_tokens
        except ValueError:
            error = "Max tokens must be an integer."

    if not error and (not name or not category or not template_text):
        error = "Name, Category, and Template text are required."

    if error:
        # Re-render the form into the same card wrapper
        return render(
            request,
            "telegram/prompts/base_prompt_edit_form.html",
            {"bp": bp, "error": error, "current_cat": request.GET.get("cat", "")},
            status=400,
        )

    # Save & return the read-only card
    bp.name            = name
    bp.category        = category
    bp.system_preamble = system_preamble
    bp.template_text   = template_text
    bp.temperature     = temperature
    bp.max_tokens      = max_tokens
    bp.is_active       = is_active
    bp.save()

    return render(request, "telegram/prompts/base_prompt_card.html", {"bp": bp})


# ───────────────────────── End Telegram base prompt ───────────────────────