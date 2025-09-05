# image_generator/admin.py
from django.contrib import admin
from .models import ImageStyle

@admin.register(ImageStyle)
class ImageStyleAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active", "is_default", "order", "updated_at", "created_by")
    list_filter = ("is_active", "is_default")
    search_fields = ("name", "slug", "guide", "notes")
    ordering = ("order", "name")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("created_at", "updated_at")

    actions = ["activate", "deactivate", "make_default"]

    @admin.action(description="Activate selected styles")
    def activate(self, request, queryset):
        queryset.update(is_active=True)

    @admin.action(description="Deactivate selected styles")
    def deactivate(self, request, queryset):
        queryset.update(is_active=False)

    @admin.action(description="Set selected style as default (single)")
    def make_default(self, request, queryset):
        obj = queryset.first()
        if obj:
            obj.is_default = True
            obj.save()

    # Stamp creator on first save
    def save_model(self, request, obj, form, change):
        if not obj.created_by_id:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
