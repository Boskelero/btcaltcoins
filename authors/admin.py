from django.contrib import admin
from .models import Author

@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ('name', 'rank', 'email', 'user', 'created_at')
    list_filter = ('rank', 'created_at')
    search_fields = ('name', 'email', 'user__username')
    ordering = ('-created_at',)

    fieldsets = (
        (None, {
            'fields': ('user', 'name', 'slug', 'rank', 'profile_image')
        }),
        ('Bio & Contact', {
            'fields': ('bio', 'email', 'x', 'telegram', 'linkedin')
        }),
        ('Metadata', {
            'fields': ('created_at',),
            'classes': ('collapse',),
        }),
    )
    readonly_fields = ('created_at',)
