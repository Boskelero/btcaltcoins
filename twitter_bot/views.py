# twitter/views.py

# ─── Django Core ───────────────────────────────────────────────
from django.contrib.auth.decorators import user_passes_test
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Q 

# ─── Third-Party & Standard Library ────────────────────────────
import base64

# ─── App Imports ───────────────────────────────────────────────
from twitter_bot.models import Tweet, TwitterBot
from prompts.models import PromptTemplate 
from .core.gpt_engine import generate_tweet_text
from .core.twitter_api import post_tweet
import re
from django.views.decorators.http import require_http_methods
from .core.twitter_api import delete_tweet as twitter_delete_tweet



# ───────────────────────────────────────────────────────────────
# Access control: staff OR superuser
# (Django's staff_member_required only checks is_staff; this allows is_superuser too.)
def staff_or_super_required(viewfunc):
    return user_passes_test(
        lambda u: u.is_authenticated and (u.is_staff or u.is_superuser),
        login_url="login",
    )(viewfunc)


# ── Dashboard ──────────────────────────────────────────────────
@staff_or_super_required
def twitter_dashboard(request):
    bot = get_object_or_404(TwitterBot, pk=1)
        # Tiny stats for context
    total_tweets  = bot.tweets.count()
    latest_tweet  = bot.tweets.order_by("-created_at").first()

    twitter_base_prompts = (
        PromptTemplate.objects
        .filter(app="twitter", is_active=True)
        .order_by("category", "name")
    )
    print('Twitter_base_prompts', twitter_base_prompts)

    ctx = {
        "bot": bot,
        "total_tweets": total_tweets,
        "latest_tweet": latest_tweet,
        "twitter_base_prompts": twitter_base_prompts, 
    }

    return render(request, "twitter-dashboard.html", ctx)


# ── Paginated Tweet List (HTMX fragment) ───────────────────────
@staff_or_super_required
def paginated_tweet_list(request, bot_id):
    bot = get_object_or_404(TwitterBot, pk=bot_id)
    page_number = request.GET.get("page", 1)
    q = (request.GET.get("q") or "").strip()

    tweets = Tweet.objects.filter(bot=bot)
    if q:
        tweets = tweets.filter(
            Q(text__icontains=q) |
            Q(tweet_url__icontains=q)
        )
    tweets = tweets.order_by("-created_at")

    paginator = Paginator(tweets, 4)
    page = paginator.get_page(page_number)

    ctx = {
        "bot": bot,
        "tweets": page.object_list,
        "page_obj": page,
        "paginator": paginator,
        "current_q": q,  # <-- for pagination links
    }

    if request.headers.get("HX-Request"):
        html = render_to_string("twitter/tweet/tweet-list.html", ctx, request=request)
        return HttpResponse(html)

    return redirect("get_twitter_bot_details", bot_id=bot_id)


# ── Edit Bot Prompt (cards/partials) ───────────────────────────
@staff_or_super_required
def edit_bot_prompt(request, pk):
    bot = get_object_or_404(TwitterBot, pk=pk)

    if request.method == "POST":
        bot.name        = request.POST.get("name", bot.name)
        bot.prompt      = request.POST.get("prompt", bot.prompt)
        bot.description = request.POST.get("description", bot.description)
        bot.slug        = request.POST.get("slug", bot.slug)
        bot.is_active   = request.POST.get("is_active") == "on"
        bot.save()
        return render(request, "twitter/prompts/twitter_bot_prompt_card.html", {"bot": bot})

    return render(request, "twitter/prompts/edit_twitter_bot_prompt_card.html", {"bot": bot})


# ── Edit Bot Details (rank, desc, etc.) ────────────────────────
from django.db.models import Count
@staff_or_super_required
def bot_details_panel(request, bot_id):
    """
    Renders a composite panel that includes:
      - A read-only summary of the bot
      - An edit form for name/rank/description
      - The bot prompt card
    On POST: saves and re-renders the same panel with an inline "Saved" notice.
    """
    bot = get_object_or_404(TwitterBot, pk=bot_id)
    bot_rank_choices = TwitterBot._meta.get_field("bot_rank").choices

    saved = False
    if request.method == "POST":
        bot.name        = request.POST.get("name", bot.name)
        bot.description = request.POST.get("description", bot.description)
        bot.bot_rank    = request.POST.get("bot_rank", bot.bot_rank)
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
def get_bot_details_card(request, bot_id):
    bot = get_object_or_404(TwitterBot, pk=bot_id)
    return render(request, "twitter/bot/bot_details_card.html", {"bot": bot})


@staff_or_super_required
def get_bot_prompt_card(request, pk):
    bot = get_object_or_404(TwitterBot, pk=pk)
    return render(request, "twitter/prompts/twitter_bot_prompt_card.html", {"bot": bot})



# ── Generate Tweet with AI (POST + CSRF exempt) ────────────────

@csrf_exempt
@staff_or_super_required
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


# ── Publish Simple Tweet  ─────────────────────────
# twitter/views.py
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404, render
from twitter_bot.models import TwitterBot, Tweet
from twitter_bot.core.twitter_api import post_tweet, TwitterAPIError

# twitter/views.py
from django.shortcuts import render, get_object_or_404
from django.views.decorators.http import require_POST, require_http_methods
from twitter_bot.models import TwitterBot, Tweet
from twitter_bot.core.twitter_api import post_tweet, delete_tweet as twitter_delete_tweet, TwitterAPIError, parse_tweet_id_from_url

# A small helper
def _trigger(resp, event_name="tweetsChanged"):
    resp["HX-Trigger"] = event_name
    return resp

@staff_or_super_required
@require_POST
def publish_tweet_view(request, pk):
    get_object_or_404(TwitterBot, pk=pk)  # permissions/ownership check
    text = (request.POST.get("tweet_text") or "").strip()
    if not text:
        return render(request, "twitter/tweet/publish_result.html", {"ok": False, "error": "Please enter some tweet text."})

    image_file  = request.FILES.get("image")
    image_bytes = image_file.read() if image_file else None

    try:
        res = post_tweet(text=text, image_bytes=image_bytes)  # returns {"tweet_id","tweet_url"}
        tweet_id  = res.get("tweet_id", "")
        tweet_url = res.get("tweet_url", "")
    except TwitterAPIError as e:
        return render(request, "twitter/tweet/publish_result.html", {"ok": False, "error": str(e)})

    Tweet.objects.create(bot_id=pk, text=text, tweet_url=tweet_url, tweet_id=tweet_id)

    resp = render(request, "twitter/tweet/publish_result.html", {
        "ok": True,
        "tweet_url": tweet_url,
        "text": text,
    })
    return _trigger(resp)  # 🔔 tell the page to refresh list + stats


@staff_or_super_required
@require_http_methods(["POST"])
def delete_tweet_view(request, tweet_id):
    tweet   = get_object_or_404(Tweet, pk=tweet_id)
    card_id = f"tweet-{tweet.id}"

    # Local-only delete (from form)
    if (request.POST.get("local") or "").strip() == "1":
        tweet.delete()
        resp = render(request, "twitter/tweet/delete_result.html", {"ok": True, "card_id": card_id, "msg": "Deleted locally."})
        return _trigger(resp)

    tw_id = (tweet.tweet_id or "").strip() or parse_tweet_id_from_url(tweet.tweet_url or "")
    if not tw_id:
        tweet.delete()
        resp = render(request, "twitter/tweet/delete_result.html", {"ok": True, "card_id": card_id, "msg": "Tweet had no ID/URL; removed locally."})
        return _trigger(resp)

    try:
        twitter_delete_tweet(tw_id)
    except TwitterAPIError as e:
        msg = str(e)
        if "not found" in msg.lower() or "404" in msg:
            tweet.delete()
            resp = render(request, "twitter/tweet/delete_result.html", {"ok": True, "card_id": card_id, "msg": "Tweet already gone on Twitter; removed locally."})
            return _trigger(resp)
        return render(request, "twitter/tweet/delete_result.html", {"ok": False, "error": f"Twitter API error: {msg}"})

    tweet.delete()
    resp = render(request, "twitter/tweet/delete_result.html", {"ok": True, "card_id": card_id, "msg": "Tweet deleted on Twitter and removed locally."})
    return _trigger(resp)


# twitter/views.py
@staff_or_super_required
def bot_stats_card(request, bot_id):
    bot = get_object_or_404(TwitterBot, pk=bot_id)
    ctx = {
        "bot": bot,
        "stats_total": bot.tweets.count(),
        "stats_scheduled": 0,
    }
    return render(request, "twitter/bot/bot-stats-card.html", ctx)
