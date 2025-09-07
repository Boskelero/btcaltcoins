# apps/banners/admin.py
from django.contrib import admin, messages
from django.utils import timezone
from .models import Banner

@admin.action(description="Deactivate expired (selected)")
def deactivate_expired(modeladmin, request, queryset):
    now = timezone.now()
    # only deactivate among the selected rows
    expired_qs = queryset.filter(active=True, ends_at__isnull=False, ends_at__lte=now)
    count = expired_qs.update(active=False)
    if count:
        messages.success(request, f"Deactivated {count} expired banner(s).")
    else:
        messages.info(request, "No selected banners were expired and active.")

@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    actions = [deactivate_expired]
    list_display = (
        "name", "position", "creative_type", "active",
        "starts_at", "ends_at", "get_total_days",
        "impressions", "impressions_today", "clicks",
    )
    list_filter  = ("position", "creative_type", "active")
    search_fields = ("name", "link_url")
    readonly_fields = ("impressions", "impressions_today", "last_impressions_reset", "clicks")

    fieldsets = (
        ("What & Where", {"fields": ("name", "position", "creative_type", "active")}),
        ("Click-through", {"fields": ("link_url",)}),
        ("Image creative", {"fields": ("image_desktop", "image_mobile", "image_alt")}),
        ("HTML / JS creative", {"fields": ("html_desktop", "html_mobile")}),
        ("Video (MP4) creative", {"fields": ("video_desktop", "video_mobile", "video_poster",
                                             "video_autoplay", "video_muted", "video_loop", "video_controls")}),
        ("Scheduling", {"fields": ("starts_at", "ends_at", "duration_days")}),
        ("Stats", {"fields": ("impressions", "impressions_today", "last_impressions_reset", "clicks")}),
    )

    def get_total_days(self, obj):
        return obj.total_days or ""
    get_total_days.short_description = "Days"
