from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string

from telegram_bot.models import TelegramBot

@login_required
def dashboard(request):
    total_bots = TelegramBot.objects.count()
    return render(request, "telegram-dashboard.html", {"total_bots": total_bots})

@login_required
def paginated_bot_list(request):
    page_number = request.GET.get("page", 1)
    bots = TelegramBot.objects.all().order_by("id")
    paginator = Paginator(bots, 9)  # 9 bots per page
    page = paginator.get_page(page_number)

    context = {
        "telegram_bots": page.object_list,   # ✅ correct key name
        "page_obj": page,
        "paginator": paginator,
    }

    # HTMX request → return partial
    if request.headers.get("HX-Request"):
        html = render_to_string(
            "partials/bot/list-of-bots.html",
            context,
            request=request,
        )
        return HttpResponse(html)

    # Non-HTMX fallback → go back to main dashboard
    return redirect("telegram:dashboard")
