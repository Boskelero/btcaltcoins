# prompts/admin.py
from django.contrib import admin
from .models import PromptTemplate

@admin.register(PromptTemplate)
class PromptTemplateAdmin(admin.ModelAdmin):
    list_display = ("name", "app", "category", "is_active", "updated_at")
    list_filter  = ("category", "is_active", "created_by")
    search_fields = ("name", "template_text", "description")
