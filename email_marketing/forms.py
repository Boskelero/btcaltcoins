# email_marketing/forms.py
from django import forms
from .models import Subscriber

class SimpleEmailForm(forms.ModelForm):
    class Meta:
        model = Subscriber
        fields = ["email_address"]  # only email on public form
        widgets = {
            "email_address": forms.EmailInput(attrs={
                "class": "form-control",
                "placeholder": "Email address",
                "required": "required",
                "autocomplete": "email",
            }),
        }

    def clean_email_address(self):
        return (self.cleaned_data["email_address"] or "").strip().lower()

    def save(self, category=None, commit=True):
        email = self.cleaned_data["email_address"]
        final_category = category or Subscriber.CATEGORY_NEWSLETTER

        obj, created = Subscriber.objects.get_or_create(
            email_address=email,
            defaults={"consent_given": True, "category": final_category},
        )

        changed = False
        if not obj.is_active:
            obj.is_active = True
            obj.unsubscribed_at = None
            changed = True

        if obj.category != final_category:
            obj.category = final_category
            changed = True

        if obj.consent_given is not True:
            obj.consent_given = True
            changed = True

        if commit and changed:
            obj.save()
        return obj
