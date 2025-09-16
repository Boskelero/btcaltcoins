# authors/admin.py
from django.contrib import admin
from .models import Author

@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    # Tables & search
    list_display = ("name", "slug", "rank", "email", "user", "created_at")
    list_filter = ("rank", "created_at")
    search_fields = ("name", "slug", "email", "user__username")
    ordering = ("-created_at",)

    # Faster user picking (built-in User admin has search fields)
    autocomplete_fields = ("user",)    # or: raw_id_fields = ("user",)

    # Auto-fill slug in the form when typing name (admin UI only)
    prepopulated_fields = {"slug": ("name",)}

    fieldsets = (
        (None, {
            "fields": ("user", "name", "slug", "rank", "profile_image")
        }),
        ("Bio & Contact", {
            "fields": ("bio", "email", "x", "telegram", "linkedin")
        }),
        ("Metadata", {
            "fields": ("created_at",),
            "classes": ("collapse",),
        }),
    )

    # created_at is always read-only; slug becomes read-only after the object exists
    def get_readonly_fields(self, request, obj=None):
        ro = ["created_at"]
        if obj:  # editing existing author → freeze slug
            ro.append("slug")
        return ro
