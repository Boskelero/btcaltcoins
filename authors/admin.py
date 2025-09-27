from django.contrib import admin
from .models import Author

@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    # List view
    list_display = ("name", "slug", "rank", "email", "user", "created_at")
    list_display_links = ("name",)
    list_filter = ("rank", "created_at")
    search_fields = ("name", "slug", "email", "user__username", "user__email")
    ordering = ("-created_at",)
    date_hierarchy = "created_at"

    # Rel fields
    autocomplete_fields = ("user",)

    # Form layout
    fieldsets = (
        (None, {
            "fields": ("user", "name", "slug", "rank", "profile_image"),
        }),
        ("Bio & Contact", {
            "fields": ("bio", "email", "x", "telegram", "linkedin"),
        }),
        ("Metadata", {
            "fields": ("created_at",),
            "classes": ("collapse",),
        }),
    )

    # Read-only fields
    readonly_fields = ("created_at",)

    def get_readonly_fields(self, request, obj=None):
        """Make slug read-only on edit, writable on add."""
        ro = list(super().get_readonly_fields(request, obj))
        if obj:  # editing existing author → freeze slug
            ro.append("slug")
        return ro

    def get_prepopulated_fields(self, request, obj=None):
        """
        Prepopulate slug from name on ADD only.
        On CHANGE forms (obj != None), return empty to avoid KeyError/JS issues.
        """
        if obj:
            return {}
        return {"slug": ("name",)}
