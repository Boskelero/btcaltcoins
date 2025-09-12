from django.contrib import admin
from .models import Subscriber

@admin.register(Subscriber)
class SubscriberAdmin(admin.ModelAdmin):
    list_display = (
        "email_address", "first_name", "last_name", "category",
        "is_active", "created_at", "unsubscribed_at",
    )
    list_filter = ("category", "is_active", "consent_given", "created_at")
    search_fields = ("email_address", "first_name", "last_name")
    ordering = ("-created_at",)
    readonly_fields = ("unsubscribe_token", "created_at", "updated_at", "unsubscribed_at")
    actions = ["mark_unsubscribed", "mark_subscribed"]

    @admin.action(description="Mark selected as unsubscribed")
    def mark_unsubscribed(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f"{updated} subscriber(s) unsubscribed.")

    @admin.action(description="Mark selected as subscribed")
    def mark_subscribed(self, request, queryset):
        updated = queryset.update(is_active=True, unsubscribed_at=None)
        self.message_user(request, f"{updated} subscriber(s) subscribed again.")
