# chatgpt/forms.py
from django import forms
from django_ckeditor_5.widgets import CKEditor5Widget
from articles.models import Article, Category
from authors.models import Author

PUBLISH_CHOICES = (("now", "Now"), ("schedule", "Schedule"))

class ArticleDraftForm(forms.ModelForm):
    publish_mode = forms.ChoiceField(
        choices=PUBLISH_CHOICES,
        initial="now",
        widget=forms.RadioSelect
    )
    publish_at = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(
            attrs={"type": "datetime-local", "id": "publish_at_input", "class": "form-control", "disabled": "disabled"}
        )
    )

    author = forms.ModelChoiceField(
        queryset=Author.objects.order_by("name"),
        widget=forms.Select(attrs={"class": "form-select"})
    )
    categories = forms.ModelMultipleChoiceField(
        queryset=Category.objects.order_by("name"),
        widget=forms.SelectMultiple(attrs={"class": "form-select", "size": 6})
    )

    class Meta:
        model = Article
        fields = [
            "title",
            "content",
            "meta_title",
            "meta_description",
            "author",
            "categories",
            "cover_image",
            "tags",
            # publish fields are declared above (not in model)
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "meta_title": forms.TextInput(attrs={"class": "form-control"}),
            "meta_description": forms.Textarea(attrs={"class": "form-control", "rows": 6}),
            "tags": forms.TextInput(attrs={"class": "form-control", "placeholder": "Comma separated"}),
            "cover_image": forms.ClearableFileInput(attrs={"class": "form-control"}),
            # CKEditor 5 widget (uses your config & supports uploads)
            "content": CKEditor5Widget(config_name="extends"),
        }

    def clean(self):
        data = super().clean()
        if data.get("publish_mode") == "schedule" and not data.get("publish_at"):
            self.add_error("publish_at", "Select a date/time for scheduled publish.")
        return data
