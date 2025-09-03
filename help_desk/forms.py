from django import forms
from .models import HelpTopic, HelpArticle


class HelpTopicForm(forms.ModelForm):
    class Meta:
        model = HelpTopic
        fields = ["name", "slug", "description", "order", "is_active"]
        widgets = {
            "name":        forms.TextInput(attrs={"class": "form-control form-control-sm", "placeholder": "e.g., ChatGPT"}),
            "slug":        forms.TextInput(attrs={"class": "form-control form-control-sm", "placeholder": "e.g., chatgpt"}),
            "description": forms.Textarea(attrs={"class": "form-control form-control-sm", "rows": 3, "placeholder": "Short description"}),
            "order":       forms.NumberInput(attrs={"class": "form-control form-control-sm", "min": 0}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Checkbox style
        self.fields["is_active"].widget.attrs.update({"class": "form-check-input"})


        
class HelpArticleForm(forms.ModelForm):
    class Meta:
        model = HelpArticle
        fields = ["topic", "title", "summary", "body", "video", "is_published","order"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Ensure CKEditor selector class is present (CKEditor5Field should provide it, this is a safety add)
        if "body" in self.fields:
            existing = self.fields["body"].widget.attrs.get("class", "")
            self.fields["body"].widget.attrs["class"] = (existing + " django_ckeditor_5").strip()

        # Selects
        if "topic" in self.fields:
            self.fields["topic"].widget.attrs.update({"class": "form-select form-select-sm"})

        # Inputs
        for name in ("title", "summary", "order"):
            if name in self.fields:
                self.fields[name].widget.attrs.update({"class": "form-control form-control-sm"})

        # File input
        if "video" in self.fields:
            self.fields["video"].widget.attrs.update({"class": "form-control form-control-sm", "accept": "video/*"})

        # Checkbox
        if "is_published" in self.fields:
            self.fields["is_published"].widget.attrs.update({"class": "form-check-input"})

        if "summary" in self.fields:
            self.fields["summary"].widget.attrs.update({"placeholder": "Short teaser for list/search cards"})
