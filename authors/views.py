from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render
from django.urls import reverse_lazy
from django.views.generic import TemplateView, ListView, CreateView, UpdateView

from authors.models import Author
from articles.models import Article
from .forms import ArticleForm
from articles.forms import EmailSubscriptionForm

email_subscribe_form = EmailSubscriptionForm()

def get_user_author(user):
    return getattr(user, "author_profile", None)

class AuthorOnlyMixin(UserPassesTestMixin):
    def test_func(self):
        author = get_user_author(self.request.user)
        return self.request.user.is_authenticated and author and author.can_access_dashboard()

    def handle_no_permission(self):
        from django.contrib.auth.views import redirect_to_login
        return redirect_to_login(self.request.get_full_path(), login_url=reverse_lazy('login'))

class AuthorDashboardView(LoginRequiredMixin, AuthorOnlyMixin, TemplateView):
    template_name = "dashboard/dashboard.html"
    login_url = reverse_lazy('login')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        author = get_user_author(self.request.user)
        my_articles = Article.objects.filter(author=author).order_by('-created_at')[:8]
        ctx.update({
            "author": author,
            "my_articles": my_articles,
            "total_articles": Article.objects.filter(author=author).count(),
            "published_count": Article.objects.filter(author=author, published=True).count(),
            "draft_count": Article.objects.filter(author=author, published=False).count(),
        })
        return ctx

class MyArticleListView(LoginRequiredMixin, AuthorOnlyMixin, ListView):
    model = Article
    template_name = "dashboard/my_articles.html"
    context_object_name = "articles"
    paginate_by = 10
    login_url = reverse_lazy('login')

    def get_queryset(self):
        author = get_user_author(self.request.user)
        return Article.objects.filter(author=author).order_by('-publish_at', '-created_at')

class MyArticleCreateView(LoginRequiredMixin, AuthorOnlyMixin, CreateView):
    model = Article
    form_class = ArticleForm
    template_name = "dashboard/article_form.html"
    success_url = reverse_lazy('author:author-my-articles')
    login_url = reverse_lazy('login')

    def form_valid(self, form):
        form.instance.author = get_user_author(self.request.user)
        return super().form_valid(form)

class MyArticleUpdateView(LoginRequiredMixin, AuthorOnlyMixin, UpdateView):
    model = Article
    form_class = ArticleForm
    template_name = "dashboard/article_form.html"
    success_url = reverse_lazy('author:author-my-articles')
    login_url = reverse_lazy('login')

    def get_queryset(self):
        author = get_user_author(self.request.user)
        return Article.objects.filter(author=author)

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
