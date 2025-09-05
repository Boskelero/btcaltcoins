# image_generator/forms.py
from django import forms
from .models import ImageStyle

class ImageStyleForm(forms.ModelForm):
    class Meta:
        model = ImageStyle
        fields = ["name", "guide", "is_active", "is_default", "order", "notes"]
        widgets = {
            "name":  forms.TextInput(attrs={"class": "form-control"}),
            "guide": forms.Textarea(attrs={"class": "form-control", "rows": 6}),
            "order": forms.NumberInput(attrs={"class": "form-control"}),
            "notes": forms.TextInput(attrs={"class": "form-control"}),
            "is_active":  forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "is_default": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }
