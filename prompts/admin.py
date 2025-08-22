# prompts/admin.py
from django.contrib import admin
from .models import PromptTemplate


@admin.register(PromptTemplate)
class PromptTemplateAdmin(admin.ModelAdmin):
    list_display = ("name", "app", "category", "slug", "is_active", "updated_at")
    list_filter = ("app", "category", "is_active")
    search_fields = ("name", "slug", "template_text", "system_preamble")
    prepopulated_fields = {"slug": ("name",)}