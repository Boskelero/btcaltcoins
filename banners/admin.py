# banners/admin.py
from django.contrib import admin
from .models import Banner

@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = (
        "name", "position", "creative_type", "active",
        "starts_at", "ends_at",
        "impressions", "impressions_today", "clicks",
    )
    list_filter  = ("position", "creative_type", "active")
    search_fields = ("name", "link_url")
    readonly_fields = ("impressions", "impressions_today", "last_impressions_reset", "clicks")

    fieldsets = (
        ("What & Where", {
            "fields": ("name", "position", "creative_type", "active"),
        }),

        # Put link_url in its own neutral section so it's not duplicated
        ("Click-through", {
            "fields": ("link_url",),
        }),

        ("Image creative", {
            "fields": ("image_desktop", "image_mobile", "image_alt"),
        }),

        ("HTML / JS creative", {
            "fields": ("html_desktop", "html_mobile"),
        }),

        ("Video (MP4) creative", {
            "fields": ("video_desktop", "video_mobile", "video_poster",
                       "video_autoplay", "video_muted", "video_loop", "video_controls"),
        }),

        ("Scheduling", {
            "fields": ("starts_at", "ends_at", "duration_days"),
        }),

        ("Stats", {
            "fields": ("impressions", "impressions_today", "last_impressions_reset", "clicks"),
        }),
    )
