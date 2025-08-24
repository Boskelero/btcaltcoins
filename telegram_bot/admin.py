
    
# telegram_bot/admin.py
from django.contrib import admin
from .models import TelegramBot, TelegramMessage


class TelegramMessageInline(admin.TabularInline):
    model = TelegramMessage
    extra = 0
    fields = ("chat_id", "message_id", "status", "media_type", "sent_at", "short_text")
    readonly_fields = ("message_id", "status", "media_type", "sent_at", "short_text")

    def short_text(self, obj):
        t = (obj.text or "").strip().replace("\n", " ")
        return (t[:80] + "…") if len(t) > 80 else t
    short_text.short_description = "Text"


@admin.register(TelegramBot)
class TelegramBotAdmin(admin.ModelAdmin):
    list_display = ("name", "display_username", "bot_rank", "is_active",
                    "uses_bot_api", "messages_count", "created_at")
    search_fields = ("name", "tg_username", "slug", "description")
    list_filter = ("is_active", "bot_rank")
    readonly_fields = ("created_at", "updated_at")
    inlines = [TelegramMessageInline]

    fieldsets = (
        ("Identity", {
            "fields": ("name", "slug", "tg_username", "image", "description", "bot_rank", "is_active"),
        }),
        ("Bot API (optional)", {
            "fields": ("bot_token",),
            "classes": ("collapse",),
        }),
        ("Telethon (optional)", {
            "fields": ("api_id", "api_hash", "string_session"),
            "classes": ("collapse",),
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
        }),
    )

    def messages_count(self, obj):
        return obj.messages.count()
    messages_count.short_description = "Messages"


@admin.register(TelegramMessage)
class TelegramMessageAdmin(admin.ModelAdmin):
    list_display = ("bot", "chat_id", "status", "media_type", "message_id", "sent_at", "created_at")
    search_fields = ("chat_id", "text", "message_id")
    list_filter = ("status", "media_type", "bot")
    date_hierarchy = "sent_at"
    readonly_fields = ("created_at",)
