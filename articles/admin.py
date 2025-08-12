# admin.py

import uuid
from django import forms
from django.contrib import admin, messages
from django.utils import timezone
from django.utils.html import format_html

from articles.models import (
    Author,
    Category,
    Article,
    ArticleCategory,
    Subscriber,
    Disclaimer,
)

# ────────────────────────────────────────────────────────────────
#  Inline for the M2M through model
# ────────────────────────────────────────────────────────────────
class ArticleCategoryInline(admin.TabularInline):
    model = ArticleCategory
    extra = 1
    sortable_field_name = "order"

# ────────────────────────────────────────────────────────────────
#  Admin for Category
# ────────────────────────────────────────────────────────────────
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name"]

# ────────────────────────────────────────────────────────────────
#  Custom Article Admin Form (for quick pinning)
# ────────────────────────────────────────────────────────────────
class ArticleAdminForm(forms.ModelForm):
    PIN_DURATION_CHOICES = [
        ("", "Select Duration"),
        ("12h", "12 Hours"),
        ("24h", "24 Hours"),
    ]

    pin_duration = forms.ChoiceField(
        choices=PIN_DURATION_CHOICES,
        required=False,
        label="Quick Pin Duration",
        help_text="Auto-sets pinned_until if selected.",
    )

    class Meta:
        model = Article
        fields = "__all__"

# ────────────────────────────────────────────────────────────────
#  Admin for Article
# ────────────────────────────────────────────────────────────────
@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    form = ArticleAdminForm
    inlines = [ArticleCategoryInline]
    readonly_fields = ("preview_token",)
    actions = ["regenerate_preview_tokens"]

    list_display = (
        "title",
        "author",
        "created_at",
        "get_categories",
        "published_status",
        "is_featured",
        "is_pinned",
        "pinned_until",
        "preview_link",
        'ai_generated',

    )

    # Custom column: Preview Link
    def preview_link(self, obj):
        if not obj.published and obj.preview_token:
            url = f"/article/{obj.slug}/preview/?token={obj.preview_token}"
            return format_html('<a href="{}" target="_blank">Preview</a>', url)
        return "Live"
    preview_link.short_description = "Preview"

    # Custom column: Categories (ordered)
    def get_categories(self, obj):
        return ", ".join(
            ac.category.name for ac in obj.articlecategory_set.all().order_by("order")
        )
    get_categories.short_description = "Categories"

    # Custom column: Published status icon
    def published_status(self, obj):
        return format_html(
            '<span style="color: green;">&#x1F7E2;</span>' if obj.published
            else '<span style="color: red;">&#x1F534;</span>'
        )
    published_status.short_description = "Published"

    # Handle save (pin logic + preview token generation)
    def save_model(self, request, obj, form, change):
        pin_duration = form.cleaned_data.get("pin_duration")
        if obj.is_pinned and pin_duration:
            try:
                hours = int(pin_duration.replace("h", ""))
                obj.pinned_until = timezone.now() + timezone.timedelta(hours=hours)
                form.cleaned_data["pin_duration"] = ""  # Clear it after use
            except ValueError:
                pass

        if not obj.preview_token:
            obj.preview_token = uuid.uuid4()

        super().save_model(request, obj, form, change)

    # Action: Regenerate preview tokens
    @admin.action(description="Regenerate preview tokens for selected drafts")
    def regenerate_preview_tokens(self, request, queryset):
        updated = 0
        for article in queryset.filter(published=False):
            article.preview_token = uuid.uuid4()
            article.save(update_fields=["preview_token"])
            updated += 1
        self.message_user(
            request,
            f"{updated} draft article(s) received new preview tokens.",
            messages.SUCCESS,
        )

# ────────────────────────────────────────────────────────────────
#  Admin for Disclaimer
# ────────────────────────────────────────────────────────────────
@admin.register(Disclaimer)
class DisclaimerAdmin(admin.ModelAdmin):
    list_display = ["label", "description"]

# ────────────────────────────────────────────────────────────────
#  Admin for Subscriber
# ────────────────────────────────────────────────────────────────
@admin.register(Subscriber)
class SubscriberAdmin(admin.ModelAdmin):
    list_display = ["email_address"]
