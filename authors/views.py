# ─── Django Core Imports ───────────────────────────────────────────────
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render


# ─── Local App Imports ─────────────────────────────────────────────────
from authors.models import  Author
from articles.forms import EmailSubscriptionForm
from articles.models import Article


email_subscribe_form = EmailSubscriptionForm()



def authors_dashboard(request):
    return None


def view_author(request, slug):
    author = get_object_or_404(Author, slug=slug)
    featured_articles = Article.objects.filter(published=True).order_by('-created_at')[:3]
    latest_news = Article.objects.filter(published=True, author=author).order_by('-publish_at')[:3]

    news_articles = Article.objects.filter(published=True, author=author).order_by('-publish_at')
    paginator = Paginator(news_articles, 4)
    page_obj = paginator.get_page(request.GET.get("page", 1))

    context = {
        'author': author,
        'featured_articles': featured_articles,
        'latest_news': latest_news,
        'page_obj': page_obj,
        'email_subscribe_form': email_subscribe_form,
    }
    template = 'cotton/article_list.html' if "HX-Request" in request.headers else 'author-page.html'
    return render(request, template, context)
