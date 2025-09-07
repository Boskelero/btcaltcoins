from django import forms
from datetime import timedelta
from .models import Banner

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
        ctype = data.get("creative_type")

        if ctype == Banner.CreativeType.HTML:
            raise forms.ValidationError("Use Super Admin to create HTML/JS banners.")

        if ctype == Banner.CreativeType.IMAGE and not (data.get("image_desktop") or data.get("image_mobile")):
            raise forms.ValidationError("Upload at least one image (desktop or mobile).")

        if ctype == Banner.CreativeType.VIDEO and not (data.get("video_desktop") or data.get("video_mobile")):
            raise forms.ValidationError("Upload at least one video (desktop or mobile).")

        # Form-level convenience: if user left Ends empty but provided Starts + Duration,
        # compute a value so the user sees it right after save.
        starts_at = data.get("starts_at")
        ends_at   = data.get("ends_at")
        days      = data.get("duration_days")

        if starts_at and days and not ends_at:
            try:
                data["ends_at"] = starts_at + timedelta(days=int(days))
            except Exception:
                pass

        return data

    def save(self, commit=True):
        """
        Ensure ends_at is computed BEFORE model.save(), regardless of model fallback.
        This covers cases where cleaned_data['ends_at'] was None but instance.ends_at
        still kept its previous value, or where the model condition didn't run.
        """
        obj = super().save(commit=False)

        starts_at = self.cleaned_data.get("starts_at")
        ends_at   = self.cleaned_data.get("ends_at")
        days      = self.cleaned_data.get("duration_days")

        if starts_at and days and not ends_at:
            try:
                obj.ends_at = starts_at + timedelta(days=int(days))
            except Exception:
                pass

        if commit:
            obj.save()
            self.save_m2m()
        return obj
