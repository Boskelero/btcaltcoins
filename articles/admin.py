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
#  Author & Category admin
# ────────────────────────────────────────────────────────────────
@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ["user"]


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name"]


# ────────────────────────────────────────────────────────────────
#  Article admin form (adds quick-pin duration)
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
#  Main Article admin
# ────────────────────────────────────────────────────────────────
@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    form = ArticleAdminForm
    inlines = [ArticleCategoryInline]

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
    )

    readonly_fields = ("preview_token",)
    actions = ["regenerate_preview_tokens"]

    # Preview column
    def preview_link(self, obj):
        if not obj.published and obj.preview_token:
            url = f"/article/{obj.slug}/preview/?token={obj.preview_token}"
            return format_html('<a href="{}" target="_blank">Preview</a>', url)
        return "Live"
    preview_link.short_description = "Preview"

    # Ensure each draft has a token + handle quick-pin
    def save_model(self, request, obj, form, change):
        # quick pin logic
        pin_duration = form.cleaned_data.get("pin_duration")
        if obj.is_pinned and pin_duration:
            try:
                hours = int(pin_duration.replace("h", ""))
                obj.pinned_until = timezone.now() + timezone.timedelta(hours=hours)
                form.cleaned_data["pin_duration"] = ""  # clear field in admin form
            except ValueError:
                pass

        # auto-generate preview token if missing
        if not obj.preview_token:
            obj.preview_token = uuid.uuid4()

        super().save_model(request, obj, form, change)

    # Admin action to refresh tokens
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

    # Helper columns
    def get_categories(self, obj):
        return ", ".join(
            ac.category.name for ac in obj.articlecategory_set.all().order_by("order")
        )
    get_categories.short_description = "Categories"

    def published_status(self, obj):
        if obj.published:
            return format_html('<span style="color: green;">&#x1F7E2;</span>')
        return format_html('<span style="color: red;">&#x1F534;</span>')
    published_status.short_description = "Published"


# ────────────────────────────────────────────────────────────────
#  Disclaimer & Subscriber
# ────────────────────────────────────────────────────────────────
@admin.register(Disclaimer)
class DisclaimerAdmin(admin.ModelAdmin):
    list_display = ["label", "description"]


@admin.register(Subscriber)
class SubscriberAdmin(admin.ModelAdmin):
    list_display = ["email_address"]








































# Old Version




# from django.contrib import admin
# from django import forms
# from django.utils import timezone
# from django.utils.html import format_html

# from articles.models import Author, Category, Article, ArticleCategory, Subscriber, Disclaimer

# # --- Inline and author/category setup ---
# class AuthorAdmin(admin.ModelAdmin):
#     list_display = ['user']

# class CategoryAdmin(admin.ModelAdmin):
#     list_display = ['name']

# class ArticleCategoryInline(admin.TabularInline):
#     model = ArticleCategory
#     extra = 1
#     sortable_field_name = "order"


# # Move this ABOVE ArticleAdmin
# from django import forms
# from .models import Article

# import uuid
# from django.utils import timezone
# from django.contrib import messages

# class ArticleAdminForm(forms.ModelForm):
#     PIN_DURATION_CHOICES = [
#         ('', 'Select Duration'),
#         ('12h', '12 Hours'),
#         ('24h', '24 Hours'),
#     ]

#     pin_duration = forms.ChoiceField(
#         choices=PIN_DURATION_CHOICES, required=False, label='Quick Pin Duration',
#         help_text='Auto-sets pinned_until if selected.'
#     )

#     class Meta:
#         model = Article
#         fields = '__all__'

# # --- Main Article admin with everything ---
# class ArticleAdmin(admin.ModelAdmin):
#     form = ArticleAdminForm
#     inlines = [ArticleCategoryInline]
#     list_display = ('title', 'author', 'created_at', 'get_categories', 'published_status', 'is_featured', 'is_pinned', 'pinned_until', 'preview_link')
#     readonly_fields = ("preview_token",)
#     def preview_link(self, obj):
#         if not obj.published and obj.preview_token:
#             url = f"/article/{obj.slug}/preview/?token={obj.preview_token}"
#             return format_html(f'<a href="{url}" target="_blank">Preview</a>')
#         return "-"


#      # 👉 ensure draft articles always have a token
#     def save_model(self, request, obj, form, change):
#         # (existing pin logic)
#         pin_duration = form.cleaned_data.get("pin_duration")
#         if obj.is_pinned and pin_duration:
#             try:
#                 hours = int(pin_duration.replace("h", ""))
#                 obj.pinned_until = timezone.now() + timezone.timedelta(hours=hours)
#                 form.cleaned_data["pin_duration"] = ""
#             except ValueError:
#                 pass

#         # NEW: auto-generate token if missing
#         if not obj.preview_token:
#             obj.preview_token = uuid.uuid4()

#         super().save_model(request, obj, form, change)

#     # 👉 admin action to regenerate tokens for safety
#     @admin.action(description="Regenerate preview tokens for selected drafts")
#     def regenerate_preview_tokens(self, request, queryset):
#         updated = 0
#         for article in queryset.filter(published=False):
#             article.preview_token = uuid.uuid4()
#             article.save(update_fields=["preview_token"])
#             updated += 1
#         self.message_user(request, f"{updated} draft article(s) got new tokens.", messages.SUCCESS)

#     actions = ["regenerate_preview_tokens"]

#     def get_categories(self, obj):
#         return ", ".join([ac.category.name for ac in obj.articlecategory_set.all().order_by('order')])
#     get_categories.short_description = 'Categories'

#     def published_status(self, obj):
#         if obj.published:
#             return format_html('<span style="color: green;">&#x1F7E2;</span>')
#         return format_html('<span style="color: red;">&#x1F534;</span>')
#     published_status.short_description = 'Published'

# # --- Disclaimer ---
# @admin.register(Disclaimer)
# class DisclaimerAdmin(admin.ModelAdmin):
#     list_display = ['label', 'description']

# # --- Subscriber ---
# class SubscriberAdmin(admin.ModelAdmin):
#     list_display = ['email_address']

# # --- Register ---
# admin.site.register(Author, AuthorAdmin)
# admin.site.register(Category, CategoryAdmin)
# admin.site.register(Article, ArticleAdmin)
# admin.site.register(Subscriber, SubscriberAdmin)
