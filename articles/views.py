# ─── Django Core Imports ───────────────────────────────────────────────
from django.contrib import messages
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.db.models import Q

# ─── Third-Party Packages ──────────────────────────────────────────────
from taggit.models import Tag

# ─── Local App Imports ─────────────────────────────────────────────────
from .forms import EmailSubscriptionForm
from articles.models import Article, Author, Category

email_subscribe_form = EmailSubscriptionForm()

def set_theme(request, theme):
    if theme in ["light", "dark"]:
        request.session["theme"] = theme
    return redirect(request.META.get("HTTP_REFERER", "/"))

def home_page(request):
    now = timezone.now()

    first_article = Article.objects.filter(published=True, is_featured=True).order_by('-publish_at').first()
    pinned_article = Article.objects.filter(published=True, is_pinned=True, pinned_until__gt=now).exclude(id=first_article.id if first_article else None).order_by('-publish_at').first()
    exclude_ids = [a.id for a in [first_article, pinned_article] if a]
    other_articles = Article.objects.filter(published=True, is_featured=True).exclude(id__in=exclude_ids).order_by('-publish_at')
    latest_news = [pinned_article] + list(other_articles[:3]) if pinned_article else list(other_articles[:4])

    news_articles = Article.objects.filter(published=True).exclude(id__in=[a.id for a in [first_article] + latest_news if a]).order_by('-publish_at')
    paginator = Paginator(news_articles, 4)
    page_obj = paginator.get_page(request.GET.get("page", 1))

    press_releases = Article.objects.filter(published=True, categories__name__iexact="Press release").order_by('-publish_at')[:4]
    altcoins = Article.objects.filter(published=True, categories__name__iexact="Altcoins").order_by('-publish_at')[:6]

    combined_articles = Article.objects.filter(
        Q(published=True, categories__name__iexact="Finance") |
        Q(published=True, categories__name__iexact="Business")
    )[:6]
    print('finance_articles: ', combined_articles)

    context = {
        'first_article': first_article,
        'latest_news': latest_news,
        'press_releases': press_releases,
        'altcoins': altcoins,
        'finance_articles':combined_articles,
        'news_articles': news_articles,
        'page_obj': page_obj,
        'email_subscribe_form': email_subscribe_form,
    }

    template = 'cotton/article_list.html' if "HX-Request" in request.headers else 'pages/home-page.html'
    return render(request, template, context)

def article_page(request, slug):
    article = get_object_or_404(Article, slug=slug, published=True)
    article.visit_count += 1
    article.save()

    altcoins = Article.objects.filter(published=True, categories__name__iexact="Altcoins").order_by('-publish_at')[:4]
    latest_news = [a for a in Article.objects.filter(published=True).order_by('-created_at')[:4] if a.slug != slug][:3]

    context = {
        'article': article,
        'latest_news': latest_news,
        'altcoins': altcoins,
        'email_subscribe_form': email_subscribe_form,
    }
    return render(request, 'pages/article-page.html', context)

def preview_article(request, slug):
    article = get_object_or_404(Article, slug=slug)
    if article.published:
        return redirect('article_page', slug=slug)

    latest_news = Article.objects.filter(published=True).order_by('-created_at')[:3]
    context = {
        'preview': True,
        'article': article,
        'latest_news': latest_news,
        'email_subscribe_form': email_subscribe_form,
    }
    return render(request, 'pages/article-page.html', context)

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
    template = 'cotton/article_list.html' if "HX-Request" in request.headers else 'pages/author-page.html'
    return render(request, template, context)

def view_category(request, categoryValue):
    try:
        category = Category.objects.get(slug=categoryValue.lower())
        all_articles = Article.objects.filter(categories=category, published=True).order_by('-created_at')

        if not all_articles.exists():
            return redirect('categories')

        first_articles = all_articles[:4]
        remaining_articles = all_articles[4:]

        paginator = Paginator(remaining_articles, 5)
        page_obj = paginator.get_page(request.GET.get("page", 1))

        context = {
            'category': category,
            'first_articles': first_articles,
            'page_obj': page_obj,
            'articles_count': all_articles.count(),
            'email_subscribe_form': email_subscribe_form,
        }

        template = 'cotton/article_list.html' if "HX-Request" in request.headers else 'pages/category.html'
        return render(request, template, context)

    except Exception as e:
        messages.error(request, f"An error occurred: {e}")
        return redirect('home_page')  # Make sure 'home_page' exists in your urls.py

def view_categories(request):
    categories = Category.objects.all()
    latest_news = Article.objects.filter(published=True).order_by('-created_at')[:3]
    context = {
        'categories': categories,
        'latest_news': latest_news,
        'email_subscribe_form': email_subscribe_form,
    }
    return render(request, 'pages/categories.html', context)

def static_page(request, template_name):
    return render(request, template_name, {'email_subscribe_form': email_subscribe_form})

def subscribe_to_newslettter(request):
    altcoins = Article.objects.filter(published=True, categories__name__iexact="Altcoins").order_by('-publish_at')[:4]
    return render(request, 'pages/newsletter.html', {'email_subscribe_form': email_subscribe_form, 'altcoins':altcoins})

def subscribe_email(request):
    if request.method == 'POST':
        form = EmailSubscriptionForm(request.POST)
        if form.is_valid():
            form.save()
            return HttpResponse('''
                <div id="form-messages" style="color:orange;">Thanks for becoming a member😘</div>
                <script>document.querySelector('.email_subscriber_form_container').remove();</script>
            ''')
        else:
            error_messages = ''.join([f'<div class="text-warning">{error}</div>' for field in form.errors for error in form.errors[field]])
            return HttpResponse(f'<div id="form-messages">{error_messages}</div>')

def search_articles(request):
    query = request.GET.get('query', '')
    page_number = request.GET.get('page', 1)

    if query:
        results = Article.objects.filter(title__icontains=query)
    else:
        results = Article.objects.none()

    paginator = Paginator(results, 10)
    page_obj = paginator.get_page(page_number)

    context = {
        'query': query,
        'page_obj': page_obj,
        'email_subscribe_form': email_subscribe_form,
    }

    # Return partial for HTMX
    if request.headers.get('HX-Request'):
        return render(request, 'cotton/article_list.html', context)

    # Full page render
    return render(request, 'pages/search-page.html', context)

def view_tag(request, tag_value):
    """
    Display all articles that contain the given tag slug.

    URL example :  /tag/bitcoin/
                   /tag/defi/?page=2
    """
    print('Viewing tag..')
    try:
        # 1️⃣  Look-up the Tag object (404 if it doesn’t exist)
        tag = get_object_or_404(Tag, slug=tag_value.lower())
        print('tag ', tag.name)
        # 2️⃣  Grab every published article that has this tag
        all_articles = (
            Article.objects
                .filter(tags=tag, published=True)
                .order_by("-created_at")
        )
        print('all_articles ', all_articles)

        # 3️⃣  If no articles → redirect to your “all tags” page
        if not all_articles.exists():
            return redirect("tags")  # make sure this URL name exists

        # Split: first 4 feature cards  /  paginated remainder
        first_articles      = all_articles[:4]
        remaining_articles  = all_articles[4:]

        paginator = Paginator(remaining_articles, 5)           # 5 per page
        page_obj  = paginator.get_page(request.GET.get("page", 1))

        context = {
            "tag"               : tag,               # for template title / meta
            "first_articles"    : first_articles,    # big cards
            "page_obj"          : page_obj,          # HTMX “load more”
            "articles_count"    : all_articles.count(),
            "email_subscribe_form": email_subscribe_form,
        }

        # 4️⃣  HTMX partial vs. full page
        template = (
            "cotton/article_list.html"
            if request.headers.get("HX-Request")
            else "pages/tag.html"                    # create this template
        )
        return render(request, template, context)

    except Exception as exc:
        messages.error(request, f"An error occurred: {exc}")
        return redirect("home_page")  # make sure 'home_page' is in urls.py





def view_featured(request):
    try:
        all_articles = Article.objects.filter(is_featured=True, published=True).order_by('-created_at')

        if not all_articles.exists():
            messages.warning(request, "No featured articles available.")
            return redirect('home_page')  # Or anywhere appropriate

        first_articles = all_articles[:4]
        remaining_articles = all_articles[4:]

        paginator = Paginator(remaining_articles, 5)
        page_obj = paginator.get_page(request.GET.get("page", 1))

        context = {
            'category': "Featured", 
            'first_articles': first_articles,
            'page_obj': page_obj,
            'articles_count': all_articles.count(),
            'email_subscribe_form': email_subscribe_form,
        }

        template = 'cotton/article_list.html' if "HX-Request" in request.headers else 'pages/category.html'
        return render(request, template, context)

    except Exception as e:
        messages.error(request, f"An error occurred: {e}")
        return redirect('home_page')
