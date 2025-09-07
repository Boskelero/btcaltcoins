from django import forms
from datetime import timedelta
from .models import Banner
from datetime import timedelta
from django.utils import timezone

class BannerCreateForm(forms.ModelForm):
    class Meta:
        model = Banner
        fields = [
            "name", "position", "creative_type",
            "image_desktop", "image_mobile",
            "video_desktop", "video_mobile", "video_poster",
            "link_url",
            "active", "starts_at", "ends_at", "duration_days",
        ]
        widgets = {
            "name":          forms.TextInput(attrs={"placeholder": "e.g. Autumn Sale Top Banner"}),
            "position":      forms.Select(),
            "creative_type": forms.Select(),
            "image_desktop": forms.FileInput(),
            "image_mobile":  forms.FileInput(),
            "video_desktop": forms.FileInput(),
            "video_mobile":  forms.FileInput(),
            "video_poster":  forms.FileInput(),
            "link_url":      forms.URLInput(attrs={"placeholder": "https://…"}),
            "active":        forms.CheckboxInput(),
            "starts_at":     forms.DateTimeInput(attrs={"type": "datetime-local"}),
            "ends_at":       forms.DateTimeInput(attrs={"type": "datetime-local"}),
            "duration_days": forms.NumberInput(attrs={"min": "1", "placeholder": "e.g. 21"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add Bootstrap classes
        for _, field in self.fields.items():
            w = field.widget
            if isinstance(w, forms.CheckboxInput):
                w.attrs.setdefault("class", "form-check-input")
            elif isinstance(w, forms.Select):
                w.attrs.setdefault("class", "form-select")
            else:
                w.attrs.setdefault("class", "form-control")

    def clean(self):
        data = super().clean()

        # ---- Make naive datetimes aware in the current timezone
        tz = timezone.get_current_timezone()
        s = data.get("starts_at")
        e = data.get("ends_at")

        if s and timezone.is_naive(s):
            data["starts_at"] = timezone.make_aware(s, tz)
        if e and timezone.is_naive(e):
            data["ends_at"] = timezone.make_aware(e, tz)

        # ---- Existing creative validations...
        ctype = data.get("creative_type")
        if ctype == Banner.CreativeType.HTML:
            raise forms.ValidationError("Use Super Admin to create HTML/JS banners.")
        if ctype == Banner.CreativeType.IMAGE and not (data.get("image_desktop") or data.get("image_mobile")):
            raise forms.ValidationError("Upload at least one image (desktop or mobile).")
        if ctype == Banner.CreativeType.VIDEO and not (data.get("video_desktop") or data.get("video_mobile")):
            raise forms.ValidationError("Upload at least one video (desktop or mobile).")

        # ---- Optional: auto-calc ends_at from starts_at + duration_days
        s = data.get("starts_at")
        e = data.get("ends_at")
        days = data.get("duration_days")
        if s and days and not e:
            data["ends_at"] = s + timedelta(days=int(days))

        return data
