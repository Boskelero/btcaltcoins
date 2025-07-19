from django import forms 
from django.forms.widgets import SelectMultiple


from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.forms import ModelForm
from articles.models import Article, Category, ArticleCategory

from django_ckeditor_5.widgets import CKEditor5Widget
from django.forms.widgets import DateTimeInput

from django.forms import CheckboxSelectMultiple

from django_select2.forms import Select2MultipleWidget

class LoginForm(forms.Form):
    username = forms.CharField()
    password = forms.CharField(widget=forms.PasswordInput)

class CreateArticleForm(forms.ModelForm):
    categories = forms.ModelMultipleChoiceField(
        queryset=Category.objects.all(),
        widget=Select2MultipleWidget(attrs={'class': 'form-control'}),
        required=False
    )

    class Meta:
        model = Article
        fields = ('slug', 'meta_title', 'meta_description', 'title', 'categories', 'cover_image', 'content', 'publish_at')
        labels = {
            'content': 'Please write content for me...',
        }
        widgets = {
            'slug': forms.TextInput(attrs={'class': 'form-control'}),
            'meta_title': forms.TextInput(attrs={'class': 'form-control'}),
            'meta_description': forms.TextInput(attrs={'class': 'form-control'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'content': CKEditor5Widget(attrs={"class": "django_ckeditor_5"}, config_name="extends"),
            'publish_at': DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control w-25'}),
        }

    def save(self, commit=True, author=None):
        # Get the instance of the article without saving to the database yet
        instance = super(CreateArticleForm, self).save(commit=False)

        # Set the author if provided
        if author:
            instance.author = author
        
        # Save the article instance to get a valid ID
        if commit:
            instance.save()

            # Clear existing article categories
            instance.articlecategory_set.all().delete()
            
            # Get the order of category IDs from the form's POST data
            category_ids = self.cleaned_data.get('categories')

            # Preserve the order in which categories were selected
            for index, category in enumerate(category_ids):
                ArticleCategory.objects.create(article=instance, category=category, order=index)
        
        return instance