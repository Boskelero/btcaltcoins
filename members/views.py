from django.shortcuts import render, redirect, get_object_or_404
from django.views import generic
from django.urls import reverse_lazy
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from .forms import LoginForm, CreateArticleForm
from articles.models import Article, Category
from django.contrib.auth.decorators import login_required


def login_user(request):
    if request.user.is_authenticated:
        return redirect('user-dashboard')
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            print('Getting username from the form: ', username)
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            if user:
                login(request, user)    
                return redirect('user-dashboard')
    else:
        form = LoginForm()
    return render(request, 'login-page.html', {'form': form})

# logout page
def logout_user(request):
    logout(request)
    return redirect('login')

@login_required
def user_dashboard(request):
    articles = Article.objects.prefetch_related('categories').filter(author=request.user).order_by('-created_at')
    for article in articles:
        # Sort categories so that "News" appears last and limit to 2 categories
        categories = article.categories.all()
        sorted_categories = sorted(categories, key=lambda c: (c.name == 'News', c.name))
        if len(sorted_categories) > 2:
            sorted_categories = sorted_categories[:1] + sorted_categories[-1:]
        article.sorted_categories = sorted_categories
    return render(request, 'user-dashboard.html', {'articles': articles})

@login_required
def add_article(request):
    if request.method == 'POST':
        form = CreateArticleForm(request.POST, request.FILES)
        if form.is_valid():
            article = form.save(commit=False, author=request.user)  # Save with author
            form.save_m2m()  # Save many-to-many relationships
            messages.success(request, 'Article is saved successfully')
            return redirect('user-dashboard')
    else:
        form = CreateArticleForm()
    
    return render(request, 'add_article.html', {'form': form})


@login_required
def delete_article(request, article_id):
    article = Article.objects.get(pk=article_id)
    article.delete()
    messages.success(request, 'Form is Deleted successful')
    return redirect('user-dashboard')

@login_required
def edit_article(request, article_id):
    article = get_object_or_404(Article, pk=article_id)
    if request.method == 'POST':
        form = CreateArticleForm(request.POST, request.FILES, instance=article)
        if form.is_valid():
            form.save()
            messages.success(request, 'Edits have been saved successfully.')
            return redirect('user-dashboard')
    else:
        form = CreateArticleForm(instance=article)
    context = {
        'article': article,
        'form': form,
    }
    return render(request, 'edit-article.html', context)

    