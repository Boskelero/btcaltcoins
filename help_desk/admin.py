from django.contrib import admin
from .models import HelpTopic, HelpArticle

@admin.register(HelpTopic)
class HelpTopicAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active", "order")
    list_editable = ("is_active", "order")
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}

@admin.register(HelpArticle)
class HelpArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "topic", "is_published", "created_at", "order", "has_video")
    list_filter = ("is_published", "topic")
    search_fields = ("title", "summary", "body")
    list_editable = ("is_published", "order")
    date_hierarchy = "created_at"
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ()
