# twitter/views.py
from django.conf import settings
from django.contrib.auth.decorators import user_passes_test
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from prompts.models import PromptTemplate
from twitter_bot.core.twitter_api import (
    TwitterAPIError,
    delete_tweet as twitter_delete_tweet,
    parse_tweet_id_from_url,
    post_tweet,
)
from twitter_bot.models import Tweet, TwitterBot
from .core.gpt_engine import generate_tweet_text


# ───────────────────────────────────────────────────────────────
# Access control: staff OR superuser
def staff_or_super_required(viewfunc):
    return user_passes_test(
        lambda u: u.is_authenticated and (u.is_staff or u.is_superuser),
        login_url="login",
        redirect_field_name=None,
    )(viewfunc)


# ───────────────────────────────────────────────────────────────
# Single-bot helper
def get_single_bot():
    """
    Return the single TwitterBot for this install, or None if not created yet.
    (Optional bootstrap from env shown below; keep commented if not needed.)
    """
    bot = TwitterBot.objects.order_by("id").first()

    # Optional: auto-create from env on a fresh DB
    # if not bot and all((
    #     getattr(settings, "TWITTER_CONSUMER_KEY", None),
    #     getattr(settings, "TWITTER_CONSUMER_SECRET", None),
    #     getattr(settings, "TWITTER_ACCESS_TOKEN", None),
    #     getattr(settings, "TWITTER_ACCESS_TOKEN_SECRET", None),
    # )):
    #     bot = TwitterBot.objects.create(
    #         name=getattr(settings, "TWITTER_BOT_NAME", "Default Bot"),
    #         consumer_key=settings.TWITTER_CONSUMER_KEY,
    #         consumer_secret=settings.TWITTER_CONSUMER_SECRET,
    #         access_token=settings.TWITTER_ACCESS_TOKEN,
    #         access_token_secret=settings.TWITTER_ACCESS_TOKEN_SECRET,
    #         bearer_token=getattr(settings, "TWITTER_BEARER_TOKEN", "") or None,
    #     )
    return bot


# ── Dashboard ──────────────────────────────────────────────────
@staff_or_super_required
@require_GET
def twitter_dashboard(request):
    bot = get_single_bot()
    if not bot:
        # Render a simple empty state telling the admin to create the bot
        return render(request, "twitter/empty_state_no_bot.html", {})
    
    total_tweets = bot.tweets.count()
    latest_tweet = bot.tweets.order_by("-created_at").first()

    twitter_base_prompts = (
        PromptTemplate.objects
        .filter(app="twitter", is_active=True)
        .order_by("category", "name")
    )

    ctx = {
        "bot": bot,
        "total_tweets": total_tweets,
        "latest_tweet": latest_tweet,
        "twitter_base_prompts": twitter_base_prompts,
    }
    return render(request, "twitter/twitter-dashboard.html", ctx)


# ── Paginated Tweet List (HTMX fragment) ───────────────────────
@staff_or_super_required
@require_GET
def paginated_tweet_list(request):
    bot = get_single_bot()
    if not bot:
        return HttpResponse("", status=404)

    page_number = request.GET.get("page", 1)
    q = (request.GET.get("q") or "").strip()

    tweets = Tweet.objects.filter(bot=bot)
    if q:
        tweets = tweets.filter(Q(text__icontains=q) | Q(tweet_url__icontains=q))
    tweets = tweets.order_by("-created_at")

    paginator = Paginator(tweets, 4)
    page = paginator.get_page(page_number)

    ctx = {
        "bot": bot,
        "tweets": page.object_list,
        "page_obj": page,
        "paginator": paginator,
        "current_q": q,
    }

    if request.headers.get("HX-Request"):
        html = render_to_string("twitter/tweet/tweet-list.html", ctx, request=request)
        return HttpResponse(html)

    # Fall back to dashboard
    return redirect("twitter:dashboard")


# ── Edit Bot Prompt (cards/partials) ───────────────────────────
@staff_or_super_required
def edit_bot_prompt(request, pk):
    bot = get_object_or_404(TwitterBot, pk=pk)

    if request.method == "POST":
        bot.name = request.POST.get("name", bot.name)
        # Only set prompt if your model actually has it
        if hasattr(bot, "prompt"):
            bot.prompt = request.POST.get("prompt", getattr(bot, "prompt"))
        bot.description = request.POST.get("description", bot.description)
        bot.slug = request.POST.get("slug", bot.slug)
        bot.is_active = request.POST.get("is_active") == "on"
        bot.save()
        return render(request, "twitter/prompts/twitter_bot_prompt_card.html", {"bot": bot})

    return render(request, "twitter/prompts/edit_twitter_bot_prompt_card.html", {"bot": bot})


# ── Edit Bot Details (rank, desc, etc.) ────────────────────────
@staff_or_super_required
def bot_details_panel(request, bot_id):
    """
    Composite panel (summary + edit form + prompt card).
    """
    bot = get_object_or_404(TwitterBot, pk=bot_id)
    bot_rank_choices = TwitterBot._meta.get_field("bot_rank").choices

    saved = False
    if request.method == "POST":
        bot.name = request.POST.get("name", bot.name)
        bot.description = request.POST.get("description", bot.description)
        bot.bot_rank = request.POST.get("bot_rank", bot.bot_rank)
        bot.save()
        saved = True

    ctx = {
        "bot": bot,
        "bot_rank_choices": bot_rank_choices,
        "saved": saved,
    }
    return render(request, "twitter/bot/bot_details_panel.html", ctx)


# ── Details cards (HTMX) ───────────────────────────────────────
@staff_or_super_required
@require_GET
def get_bot_details_card(request, bot_id):
    bot = get_object_or_404(TwitterBot, pk=bot_id)
    return render(request, "twitter/bot/bot_details_card.html", {"bot": bot})


@staff_or_super_required
def get_bot_prompt_card(request, pk):
    bot = get_object_or_404(TwitterBot, pk=pk)
    return render(request, "twitter/prompts/twitter_bot_prompt_card.html", {"bot": bot})


# ── Generate Tweet with AI (POST + CSRF protected) ─────────────
@staff_or_super_required
@csrf_protect
@require_POST
def generate_tweet_view(request, pk):
    bot = get_object_or_404(TwitterBot, pk=pk)
    user_prompt = (request.POST.get("prompt") or "").strip()

    tweet_text = generate_tweet_text(prompt=user_prompt)
    if not tweet_text:
        return HttpResponse(
            "<div class='alert alert-danger'>⚠️ Error generating tweet text. Please try again later.</div>"
        )
    return render(request, "twitter/forms/tweet_preview_form.html", {"tweet_text": tweet_text, "bot": bot})


# ── Publish Simple Tweet  ──────────────────────────────────────
def _trigger(resp, event_name="tweetsChanged"):
    resp["HX-Trigger"] = event_name
    return resp


MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_MIME = {"image/png", "image/jpeg", "image/webp"}

@staff_or_super_required
@require_POST
@csrf_protect
def publish_tweet_view(request, pk):
    bot = get_object_or_404(TwitterBot, pk=pk)
    text = (request.POST.get("tweet_text") or "").strip()
    if not text:
        return render(
            request,
            "twitter/tweet/publish_result.html",
            {"ok": False, "error": "Please enter some tweet text."},
        )

    image_bytes = None
    image_file = request.FILES.get("image")
    if image_file:
        if getattr(image_file, "size", 0) > MAX_IMAGE_BYTES:
            return render(
                request,
                "twitter/tweet/publish_result.html",
                {"ok": False, "error": "Image too large (max 5 MB)."},
            )
        if (image_file.content_type or "").lower() not in ALLOWED_MIME:
            return render(
                request,
                "twitter/tweet/publish_result.html",
                {"ok": False, "error": "Unsupported image type."},
            )
        image_bytes = image_file.read()

    try:
        res = post_tweet(text=text, image_bytes=image_bytes)
        tweet_id = res.get("tweet_id", "")
        tweet_url = res.get("tweet_url", "")
    except TwitterAPIError as e:
        return render(
            request,
            "twitter/tweet/publish_result.html",
            {"ok": False, "error": str(e)},
        )

    # Save tweet with publish flag
    Tweet.objects.create(
        bot=bot,
        text=text,
        tweet_url=tweet_url,
        tweet_id=tweet_id,
        is_published=True,  # ✅ mark published
    )

    resp = render(
        request,
        "twitter/tweet/publish_result.html",
        {"ok": True, "tweet_url": tweet_url, "text": text},
    )
    return _trigger(resp)


@staff_or_super_required
@require_http_methods(["POST"])
@csrf_protect
def delete_tweet_view(request, tweet_id):
    tweet = get_object_or_404(Tweet, pk=tweet_id)
    # Access check (single-bot: still fine to keep)
    get_object_or_404(TwitterBot, pk=tweet.bot_id)

    card_id = f"tweet-{tweet.id}"

    # Local-only delete (from form)
    if (request.POST.get("local") or "").strip() == "1":
        tweet.delete()
        resp = render(
            request,
            "twitter/tweet/delete_result.html",
            {"ok": True, "card_id": card_id, "msg": "Deleted locally."},
        )
        return _trigger(resp)

    tw_id = (tweet.tweet_id or "").strip() or parse_tweet_id_from_url(tweet.tweet_url or "")
    if not tw_id:
        tweet.delete()
        resp = render(
            request,
            "twitter/tweet/delete_result.html",
            {"ok": True, "card_id": card_id, "msg": "Tweet had no ID/URL; removed locally."},
        )
        return _trigger(resp)

    try:
        twitter_delete_tweet(tw_id)
    except TwitterAPIError as e:
        msg = str(e)
        if "not found" in msg.lower() or "404" in msg:
            tweet.delete()
            resp = render(
                request,
                "twitter/tweet/delete_result.html",
                {"ok": True, "card_id": card_id, "msg": "Tweet already gone on Twitter; removed locally."},
            )
            return _trigger(resp)
        return render(
            request,
            "twitter/tweet/delete_result.html",
            {"ok": False, "error": f"Twitter API error: {msg}"},
        )

    tweet.delete()
    resp = render(
        request,
        "twitter/tweet/delete_result.html",
        {"ok": True, "card_id": card_id, "msg": "Tweet deleted on Twitter and removed locally."},
    )
    return _trigger(resp)


@staff_or_super_required
@require_GET
def bot_stats_card(request, bot_id):
    # Single-bot: ignore the URL param and show the single bot’s stats
    bot = get_single_bot()
    if not bot:
        return HttpResponse("", status=404)

    ctx = {
        "bot": bot,
        "stats_total": bot.tweets.count(),
        "stats_scheduled": bot.tweets.filter(is_published=False, scheduled_for__isnull=False).count(),
    }
    return render(request, "twitter/bot/bot-stats-card.html", ctx)
