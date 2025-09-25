from __future__ import annotations

import re
from datetime import timedelta
from typing import Optional, Iterable

from django import forms
from django.utils import timezone
from django.utils.text import slugify
from django_ckeditor_5.widgets import CKEditor5Widget
from taggit.forms import TagField, TagWidget  # taggit field/widget

from articles.models import Article, Category, Disclaimer
from authors.models import Author
from articles.utils.html_clean import clean_links_and_colors

# ────────────────────────────────────────────────────────────────────────
# Choices (module-level, so both create/edit can reuse)
# ────────────────────────────────────────────────────────────────────────
PUBLISH_CHOICES_CREATE = (
    ("now", "Publish now"),
    ("schedule", "Schedule"),
)
PUBLISH_CHOICES_EDIT = (
    ("keep", "Keep current time"),
    ("now", "Publish now"),
    ("schedule", "Schedule"),
)
PIN_CHOICES = (
    ("12", "12 hours"),
    ("24", "24 hours"),
)


class ArticleForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = ["title", "slug", "content", "cover_image", "published", "publish_at", "categories"]
        widgets = {"publish_at": forms.DateTimeInput(attrs={"type": "datetime-local"})}

    def clean_content(self):
        html = self.cleaned_data.get("content", "")
        return clean_links_and_colors(html)


class ArticleAuthorForm(forms.ModelForm):
    slug = forms.CharField(
        required=False,
        widget=forms.TextInput(
            attrs={
                "placeholder": "Leave blank to auto-generate from the title",
                "class": "form-control",
                "id": "id_slug",
            }
        ),
    )

    # Publish controls (choices/initial overridden in __init__ depending on create vs edit)
    publish_mode = forms.ChoiceField(
        choices=PUBLISH_CHOICES_CREATE,
        initial="now",
        widget=forms.RadioSelect,
        required=True,
    )
    publish_at = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(
            attrs={"type": "datetime-local", "id": "publish_at_input", "class": "form-control"}
        ),
    )

    # Core selects
    author = forms.ModelChoiceField(
        queryset=Author.objects.none(), widget=forms.Select(attrs={"class": "form-select"})
    )
    categories = forms.ModelMultipleChoiceField(
        queryset=Category.objects.order_by("name"),
        widget=forms.SelectMultiple(attrs={"class": "form-select", "size": 6}),
        required=False,
    )
    disclaimer = forms.ModelChoiceField(
        queryset=Disclaimer.objects.none(),
        required=False,
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    # Tags
    tags = TagField(
        required=False, widget=TagWidget(attrs={"class": "form-control", "placeholder": "Comma separated"})
    )

    # Flags (hidden for non-staff in __init__)
    social_media_push = forms.BooleanField(
        required=False, widget=forms.CheckboxInput(attrs={"class": "form-check-input"})
    )
    is_featured = forms.BooleanField(
        required=False, widget=forms.CheckboxInput(attrs={"class": "form-check-input"})
    )
    google_index = forms.BooleanField(
        required=False, initial=True, widget=forms.CheckboxInput(attrs={"class": "form-check-input"})
    )
    ai_generated = forms.BooleanField(
        required=False, initial=False, widget=forms.CheckboxInput(attrs={"class": "form-check-input"})
    )

    # Pinning (staff only; computed)
    is_pinned = forms.BooleanField(
        required=False, widget=forms.CheckboxInput(attrs={"class": "form-check-input"})
    )
    pinned_duration = forms.ChoiceField(choices=PIN_CHOICES, required=False, widget=forms.RadioSelect)
    pinned_until = forms.DateTimeField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = Article
        fields = [
            "title",
            "slug",
            "content",
            "meta_title",
            "meta_description",
            "keywords",
            "tags",
            "cover_image",
            "image_source_name",
            "image_url_source",
            "author",
            "categories",
            "disclaimer",
            "social_media_push",
            "is_featured",
            "google_index",
            "ai_generated",
            "is_pinned",
            "pinned_until",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "meta_title": forms.TextInput(attrs={"class": "form-control"}),
            "meta_description": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "keywords": forms.TextInput(attrs={"class": "form-control", "placeholder": "Comma separated"}),
            "cover_image": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "image_source_name": forms.TextInput(attrs={"class": "form-control"}),
            "image_url_source": forms.URLInput(attrs={"class": "form-control"}),
            "content": CKEditor5Widget(config_name="extends"),
        }

    # ---------- helpers ----------
    def clean_slug(self):
        s = (self.cleaned_data.get("slug") or "").strip()
        return slugify(s) if s else ""

    @staticmethod
    def _csv_to_list(value: str) -> list[str]:
        if not value:
            return []
        value = value.strip().strip("[]")
        parts = re.split(r"[,\n]+", value)
        return [p.strip().strip("'").strip('"') for p in parts if p.strip().strip("'").strip('"')]

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        assert user is not None, "ArticleAuthorForm requires user=..."

        is_super = user.is_superuser
        is_staff = user.is_staff

        # Authors & disclaimers
        if is_staff or is_super:
            self.fields["author"].queryset = Author.objects.order_by("name")
            self.fields["disclaimer"].queryset = Disclaimer.objects.order_by("label")
        else:
            # Normal author → bind to their own Author profile, and REMOVE the field
            my_author = Author.objects.filter(user=user).first()
            self.fields.pop("author", None)
            self._bound_nonstaff_author = my_author  # optional pointer

            # External contributors → force “Sponsor” disclaimer (best-effort)
            sponsor_qs = Disclaimer.objects.filter(label__icontains="sponsor")
            if getattr(my_author, "rank", "") == "external" and sponsor_qs.exists():
                self.fields["disclaimer"].queryset = sponsor_qs
                self.fields["disclaimer"].initial = sponsor_qs.first()
                self.fields["disclaimer"].widget = forms.HiddenInput()
            else:
                self.fields["disclaimer"].queryset = Disclaimer.objects.order_by("label")

            # Hide staff-only flags & pinning
            for name in (
                "social_media_push",
                "is_featured",
                "google_index",
                "ai_generated",
                "is_pinned",
                "pinned_duration",
                "pinned_until",
            ):
                self.fields.pop(name, None)

        # Prefill tags nicely on edit
        if self.instance.pk and "tags" in self.fields:
            try:
                self.fields["tags"].initial = ", ".join(self.instance.tags.names())
            except Exception:
                pass

        # Prefill keywords as CSV if the model stores a list/array
        if self.instance.pk and "keywords" in self.fields:
            kw = getattr(self.instance, "keywords", None)
            if isinstance(kw, (list, tuple)):
                self.initial["keywords"] = ", ".join(str(k) for k in kw if str(k).strip())

        # ----- dynamic publish_mode + initial publish_at -----
        inst = getattr(self, "instance", None)
        if inst and inst.pk:
            # EDIT: offer keep/now/schedule and default to keep
            self.fields["publish_mode"].choices = PUBLISH_CHOICES_EDIT
            self.fields["publish_mode"].initial = "keep"
            if inst.publish_at:
                self.initial["publish_at"] = inst.publish_at
        else:
            # CREATE: only now/schedule
            self.fields["publish_mode"].choices = PUBLISH_CHOICES_CREATE
            self.fields["publish_mode"].initial = "now"

    # ---------- cleaning ----------
    def clean(self):
        data = super().clean()
        mode = data.get("publish_mode")

        # Only enforce a datetime when explicitly scheduling
        if mode == "schedule" and not data.get("publish_at"):
            self.add_error("publish_at", "Select a date/time for scheduled publish.")

        # Pinning rule (staff only; fields exist)
        if "is_pinned" in self.fields and data.get("is_pinned"):
            duration = data.get("pinned_duration")
            if duration not in {"12", "24"}:
                self.add_error("pinned_duration", "Choose 12h or 24h.")
            else:
                data["pinned_until"] = timezone.now() + timedelta(hours=int(duration))
        else:
            if "pinned_until" in data:
                data["pinned_until"] = None

        return data

    def clean_keywords(self):
        kw = self.cleaned_data.get("keywords")
        # normalize to list first (handles pasted "[ 'A', 'B' ]", newlines, etc.)
        if isinstance(kw, str):
            parts = self._csv_to_list(kw)
        else:
            parts = list(kw or [])

        # strip + de-dup (preserve order)
        parts = [p.strip() for p in parts if p and p.strip()]
        parts = list(dict.fromkeys(parts))

        # return CSV string for CharField storage
        return ", ".join(parts)


    def clean_tags(self):
        """Be lenient: if someone pasted '[<Tag: A>, <Tag: B>]' clean it to ['A','B']"""
        tags = self.cleaned_data.get("tags")
        if isinstance(tags, str):
            cleaned = re.sub(r"<\s*Tag\s*:\s*", "", tags)
            cleaned = cleaned.replace(">", "")
            cleaned = cleaned.strip("[]")
            return self._csv_to_list(cleaned)
        return tags or []


class AuthorEditForm(forms.ModelForm):
    class Meta:
        model = Author
        fields = [
            "profile_image",
            "name",
            "bio",
            "x",
            "telegram",
            "linkedin",
            "email",
            "rank",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "bio": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "x": forms.URLInput(attrs={"class": "form-control"}),
            "telegram": forms.URLInput(attrs={"class": "form-control"}),
            "linkedin": forms.URLInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "rank": forms.Select(attrs={"class": "form-select"}),
            "profile_image": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        assert user is not None, "AuthorEditForm requires user=..."
        if not (user.is_staff or user.is_superuser):
            self.fields.pop("rank", None)





