from datetime import datetime, timedelta, timezone as py_tz

from django import forms
from django.db.models import Q
from django.utils import timezone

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
        # bootstrap classes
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

        # --- creative validations
        ctype = data.get("creative_type")
        if ctype == Banner.CreativeType.HTML:
            raise forms.ValidationError("Use Super Admin to create HTML/JS banners.")
        if ctype == Banner.CreativeType.IMAGE and not (data.get("image_desktop") or data.get("image_mobile")):
            raise forms.ValidationError("Upload at least one image (desktop or mobile).")
        if ctype == Banner.CreativeType.VIDEO and not (data.get("video_desktop") or data.get("video_mobile")):
            raise forms.ValidationError("Upload at least one video (desktop or mobile).")

        # --- make datetimes TZ-aware
        def aware(dt):
            if not dt:
                return None
            tz = timezone.get_current_timezone()
            return timezone.make_aware(dt, tz) if timezone.is_naive(dt) else dt

        s = aware(data.get("starts_at"))
        e = aware(data.get("ends_at"))
        data["starts_at"], data["ends_at"] = s, e

        # --- convenience: ends_at from duration
        days = data.get("duration_days")
        if s and days and not e:
            e = s + timedelta(days=int(days))
            data["ends_at"] = e

        # must be strictly increasing
        if s and e and not (s < e):
            self.add_error("ends_at", "Ends at must be after Starts at.")
            return data

        # --- overlap guard per position
        pos = data.get("position")
        if not pos:
            return data  # let model field validation handle missing position

        # Allow totally unscheduled **and inactive** drafts without blocking
        if not s and not e and not data.get("active"):
            return data

        # Treat None as open interval
        start_for_calc = s or datetime.min.replace(tzinfo=py_tz.utc)
        end_for_calc   = e or datetime.max.replace(tzinfo=py_tz.utc)

        qs = Banner.objects.filter(position=pos)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)

        # overlap if (A.start < B.end) & (B.start < A.end)
        overlaps = qs.filter(
            Q(starts_at__isnull=True) | Q(starts_at__lt=end_for_calc)
        ).filter(
            Q(ends_at__isnull=True) | Q(ends_at__gt=start_for_calc)
        )

        if overlaps.exists():
            names = list(overlaps.values_list("name", flat=True)[:3])
            more = overlaps.count() - len(names)
            msg = "Schedule overlaps another banner in this position: " + ", ".join(names)
            if more > 0:
                msg += f" (plus {more} more)"
            # attach to the time fields so the user sees where to fix it
            self.add_error("starts_at", msg)
            self.add_error("ends_at", msg)
            raise forms.ValidationError(msg)

        return data

    def save(self, commit=True):
        """
        Ensure ends_at is computed before model.save() when starts_at+duration provided.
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
