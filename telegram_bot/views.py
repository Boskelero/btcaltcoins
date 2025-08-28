# telegram_bot/views.py

# ───────────────────────── Imports ─────────────────────────
import re

from django.contrib.auth.decorators import user_passes_test
from django.core.paginator import Paginator
from django.db.models import Q, F
from django.shortcuts import get_object_or_404, render, redirect
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from prompts.models import PromptTemplate
from .models import TelegramBot, TelegramMessage
from .core.telegram_api import (
    send_message_auto,
    delete_message_auto,
    TelegramAPIError,
)


# ──────────────────────── Access control ───────────────────────
def staff_or_super_required(viewfunc):
    """Allow staff or superusers only."""
    return user_passes_test(
        lambda u: u.is_authenticated and (u.is_staff or u.is_superuser),
        login_url="login",
    )(viewfunc)


# ───────────────────────── Helpers ─────────────────────────
def _trigger(resp, event_name="messagesChanged"):
    """Attach an HTMX client-side event to the response headers."""
    resp["HX-Trigger"] = event_name
    return resp


CRYPTO_MOD_USERNAME = "cryptonic-dev"

def _quick_channel_for(user) -> str | None:
    """Quick-pick default channel for the Cryptonic moderator."""
    if not user or not user.is_authenticated:
        return None
    return "@CryptonicNewsChannel" if (user.get_username() or "").strip().lower() == CRYPTO_MOD_USERNAME else None


# ─────────────────────── Dashboard (list bots) ───────────────────────
@staff_or_super_required
def dashboard(request):
    bots = TelegramBot.objects.all()
    ctx = {
        "total_bots": bots.count(),
        "bots": bots,
    }
    return render(request, "telegram/telegram-dashboard.html", ctx)


# ─────────────────────── Bot details (full page) ───────────────────────
@staff_or_super_required
def get_telegram_bot_details(request, bot_id: int):
    bot = get_object_or_404(TelegramBot, pk=bot_id)

    # Newest by sent_at, then by created_at; put unsent (NULL sent_at) last
    messages = bot.messages.order_by(F("sent_at").desc(nulls_last=True), "-created_at")

    ctx = {
        "bot": bot,
        "total_messages": messages.count(),
        "messages": messages,  # if you render any list here
        "telegram_base_prompts": (
            PromptTemplate.objects
            .filter(app=PromptTemplate.App.TELEGRAM)
            .order_by("category", "name")
        ),
    }
    return render(request, "telegram/bot/bot-dashboard.html", ctx)


# ───────────────── Feature panel (header + stats) fragment ────────────────
@staff_or_super_required
def bot_feature_panel(request, bot_id: int):
    bot = get_object_or_404(TelegramBot, pk=bot_id)
    ctx = {
        "bot": bot,
        "stats_total": TelegramMessage.objects.filter(
            bot=bot, status=TelegramMessage.Status.SENT
        ).count(),
        "stats_scheduled": TelegramMessage.objects.filter(
            bot=bot, status=TelegramMessage.Status.QUEUED
        ).count(),
    }
    return render(request, "telegram/bot/bot-feature-panel.html", ctx)


# ────────────────── Prompts (Telegram) – list + edit ──────────────────
@staff_or_super_required
def base_prompts_list(request):
    """Small list (no search/paginator) for Telegram prompts."""
    prompts = (
        PromptTemplate.objects
        .filter(app=PromptTemplate.App.TELEGRAM)
        .order_by("category", "name")
    )
    tpl = (
        "telegram/prompts/base_prompts_list.html"
        if request.headers.get("HX-Request")
        else "telegram/prompts/base_prompts_page.html"
    )
    return render(request, tpl, {"prompts": prompts})


@staff_or_super_required
@require_http_methods(["GET", "POST"])
def base_prompt_edit(request, pk: int):
    """Edit a single PromptTemplate belonging to Telegram app."""
    pt = get_object_or_404(PromptTemplate, pk=pk, app=PromptTemplate.App.TELEGRAM)

    if request.method == "GET":
        return render(request, "telegram/prompts/base_prompt_form.html", {"pt": pt})

    # POST: update fields
    pt.name = (request.POST.get("name") or pt.name).strip()
    pt.system_preamble = (request.POST.get("system_preamble") or "").strip()
    pt.template_text = (request.POST.get("template_text") or "").strip()

    cat = request.POST.get("category") or pt.category
    valid_cats = {c[0] for c in PromptTemplate.Category.choices}
    if cat in valid_cats:
        pt.category = cat

    temp = request.POST.get("temperature")
    if temp not in (None, ""):
        try:
            pt.temperature = float(temp)
        except ValueError:
            pass

    max_toks = request.POST.get("max_tokens")
    if max_toks not in (None, ""):
        try:
            pt.max_tokens = int(max_toks)
        except ValueError:
            pass

    pt.is_active = bool(request.POST.get("is_active"))
    pt.save()

    return render(request, "telegram/prompts/base_prompt_card.html", {"pt": pt})


# ─────────────────── Messages list (HTMX paginated) ───────────────────
@staff_or_super_required
def paginated_message_list(request, bot_id: int):
    bot = get_object_or_404(TelegramBot, pk=bot_id)
    q       = (request.GET.get("q") or "").strip()
    status  = (request.GET.get("status") or "").strip()
    page_no = request.GET.get("page", 1)

    qs = TelegramMessage.objects.filter(bot=bot).order_by("-sent_at", "-created_at")
    if status:
        qs = qs.filter(status=status)
    if q:
        qs = qs.filter(Q(text__icontains=q) | Q(chat_id__icontains=q))

    paginator = Paginator(qs, 4)
    page_obj  = paginator.get_page(page_no)

    ctx = {
        "bot": bot,
        "messages": page_obj.object_list,
        "page_obj": page_obj,
        "paginator": paginator,
        "current_q": q,
        "current_status": status,
    }

    if request.headers.get("HX-Request"):
        return render(request, "telegram/message/message-list.html", ctx)

    return redirect("telegram:get-telegram-bot-details", bot_id=bot.id)


# ───────────── Bot details panel (edit + inline save) ─────────────
@staff_or_super_required
@require_http_methods(["GET", "POST"])
def bot_details_panel(request, bot_id):
    """
    Renders a composite panel that includes a small edit form and read-only info.
    On POST: saves and fires 'botChanged' so the feature panel refreshes.
    """
    bot = get_object_or_404(TelegramBot, pk=bot_id)
    bot_rank_choices = TelegramBot._meta.get_field("bot_rank").choices

    saved = False
    if request.method == "POST":
        bot.name        = request.POST.get("name", bot.name)
        bot.description = request.POST.get("description", bot.description)
        bot.bot_rank    = request.POST.get("bot_rank", bot.bot_rank)
        bot.save()
        saved = True

    ctx = {"bot": bot, "bot_rank_choices": bot_rank_choices, "saved": saved}
    resp = render(request, "telegram/bot/bot_details_panel.html", ctx)
    if saved:
        _trigger(resp, "botChanged")  # refresh feature panel (header + stats)
    return resp


# ─────────────────────── Send message (simple) ───────────────────────
@staff_or_super_required
@require_POST
def publish_message_view(request, bot_id: int):
    bot = get_object_or_404(TelegramBot, pk=bot_id)

    chat_id = (request.POST.get("chat_id") or "").strip()
    text    = (request.POST.get("text") or "").strip()
    image   = request.FILES.get("image")  # optional

    # Quick-pick fallback for the cryptonic moderator
    if not chat_id:
        fallback = _quick_channel_for(request.user)
        if fallback:
            chat_id = fallback

    if not chat_id and not (text or image):
        return render(
            request,
            "telegram/message/publish_result.html",
            {"ok": False, "error": "Provide chat and a message or image."},
        )

    try:
        res = send_message_auto(bot=bot, chat_id=chat_id, text=text, image_file=image)
    except TelegramAPIError as e:
        return render(
            request,
            "telegram/message/publish_result.html",
            {"ok": False, "error": str(e)},
        )

    message_id = res.get("message_id")
    media_type = TelegramMessage.MediaType.PHOTO if image else TelegramMessage.MediaType.TEXT

    TelegramMessage.objects.create(
        bot=bot,
        chat_id=chat_id,
        message_id=message_id,
        text=text,
        media_type=media_type,
        status=TelegramMessage.Status.SENT,
        sent_at=timezone.now(),
    )

    resp = render(
        request,
        "telegram/message/publish_result.html",
        {"ok": True, "message_id": message_id, "chat_id": chat_id, "text": text},
    )
    return _trigger(resp, "messagesChanged")


# ───────────────────────── Delete message ─────────────────────────
@staff_or_super_required
@require_http_methods(["POST"])  # from HTMX form
def delete_message_view(request, msg_id: int):
    msg = get_object_or_404(TelegramMessage, pk=msg_id)
    bot = msg.bot
    card_id = f"msg-{msg.id}"

    # Local-only deletion (no Telegram call) if requested or no message_id recorded
    if (request.POST.get("local") or "").strip() == "1" or not msg.message_id:
        msg.delete()
        resp = render(
            request,
            "telegram/message/delete_result.html",
            {"ok": True, "card_id": card_id, "msg_txt": "Removed from database."},
        )
        return _trigger(resp)

    # Try deleting on Telegram, treat “not found” as already removed remotely
    try:
        delete_message_auto(bot=bot, chat_id=msg.chat_id, message_id=msg.message_id)
    except TelegramAPIError as e:
        emsg = str(e)
        if "not found" in emsg.lower() or "message to delete not found" in emsg.lower():
            msg.delete()
            resp = render(
                request,
                "telegram/message/delete_result.html",
                {
                    "ok": True,
                    "card_id": card_id,
                    "msg_txt": "Message already gone on Telegram; removed locally.",
                },
            )
            return _trigger(resp)

        return render(
            request,
            "telegram/message/delete_result.html",
            {"ok": False, "error": f"Telegram error: {emsg}"},
        )

    # Success on Telegram → delete locally
    msg.delete()
    resp = render(
        request,
        "telegram/message/delete_result.html",
        {"ok": True, "card_id": card_id, "msg_txt": "Message deleted on Telegram and removed locally."},
    )
    return _trigger(resp)



# ───────────────────────── Generate AI message ─────────────────────────
# telegram_bot/views.py (add this near your other views)
from django.views.decorators.http import require_POST
from .core.gpt_engine import generate_message_text

@staff_or_super_required
@require_POST
def generate_ai_message(request, bot_id: int):
    bot = get_object_or_404(TelegramBot, pk=bot_id)
    prompt = (request.POST.get("prompt") or "").strip()

    ai_text = generate_message_text(prompt=prompt)
    if not ai_text:
        return render(request, "telegram/message/publish_result.html", {
            "ok": False,
            "error": "⚠️ Error generating message. Please try again later.",
        })

    # Return the send form partial with ai_text injected into the textarea
    return render(
        request,
        "telegram/message/forms/create-message.html",
        {"bot": bot, "ai_text": ai_text},
    )
