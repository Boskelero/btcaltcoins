from django import forms
from articles.models import Article

class ArticleForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = [
            'title', 'slug', 'content', 'cover_image',
            'published', 'publish_at', 'categories',
        ]
        widgets = {
            'publish_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }
