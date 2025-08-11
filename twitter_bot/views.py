from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.template.loader import render_to_string
from twitter_bot.models import TwitterBot

@login_required
def twitter_dashboard(request):
    total_bots = TwitterBot.objects.count()
    return render(request, "twitter-dashboard.html", {"total_bots": total_bots})

@login_required
def paginated_bot_list(request):
    page_number = request.GET.get("page", 1)
    bots = TwitterBot.objects.all().order_by("id")
    paginator = Paginator(bots, 9)
    page = paginator.get_page(page_number)

    context = {
        "twitter_bots": page.object_list,
        "page_obj": page,
        "paginator": paginator,
    }

    if request.headers.get("HX-Request"):
        html = render_to_string(
            "partials/bot/list-of-twitter-bots.html",   # ← namespaced + correct filename
            context,
            request=request,
        )
        return HttpResponse(html)

    return redirect("twitter:dashboard")
