from django.contrib import admin
from .models import TelegramBot



@admin.register(TelegramBot)
class BotAdmin(admin.ModelAdmin):
    list_display = ("name", "tg_username", "bot_rank", "created_at")
    list_filter = ("bot_rank", "created_at")
    search_fields = ("name", "tg_username")
    readonly_fields = ("created_at",)


    
