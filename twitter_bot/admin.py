from django.contrib import admin
from django.utils.text import slugify
from .models import TwitterBot, Tweet


# ───── Actions ─────────────────────────────────────────────────

@admin.action(description="Regenerate slug from name")
def regenerate_slug(modeladmin, request, queryset):
    for bot in queryset:
        base_slug = slugify(bot.name)
        slug = base_slug
        counter = 1
        while TwitterBot.objects.exclude(pk=bot.pk).filter(slug=slug).exists():
            slug = f"{base_slug}-{counter}"
            counter += 1
        bot.slug = slug
        bot.save(update_fields=["slug"])


@admin.action(description="Mark selected tweets as published")
def mark_published(modeladmin, request, queryset):
    queryset.update(is_published=True)

@admin.action(description="Mark selected tweets as unpublished (draft)")
def mark_unpublished(modeladmin, request, queryset):
    queryset.update(is_published=False)


# ───── Inlines ─────────────────────────────────────────────────

class TweetInline(admin.TabularInline):
    model = Tweet
    extra = 0
    fields = ("text", "is_published", "scheduled_for", "tweet_url", "tweet_id", "created_at")
    readonly_fields = ("created_at", "tweet_id", "tweet_url")
    ordering = ("-created_at",)


# ───── TwitterBot admin ────────────────────────────────────────

@admin.register(TwitterBot)
class TwitterBotAdmin(admin.ModelAdmin):
    list_display = ("name", "bot_rank", "is_active", "description")
    list_filter  = ("is_active", "bot_rank")
    search_fields = ("name", "slug", "description")
    actions = [regenerate_slug]
    readonly_fields = ("slug",)  # slug is generated in save()
    inlines = [TweetInline]

    fieldsets = (
        (None, {
            "fields": ("name", "slug", "is_active", "bot_rank", "description")
        }),
        ("Twitter Credentials", {
            "fields": ("consumer_key", "consumer_secret",
                       "access_token", "access_token_secret", "bearer_token"),
            "classes": ("collapse",),
        }),
    )


# ───── Tweet admin ─────────────────────────────────────────────

@admin.register(Tweet)
class TweetAdmin(admin.ModelAdmin):
    list_display  = ("bot", "short_text", "is_published", "scheduled_for",
                     "tweet_url", "tweet_id", "created_at")
    list_filter   = ("bot", "is_published")
    search_fields = ("text", "tweet_url", "tweet_id")
    actions       = [mark_published, mark_unpublished]
    date_hierarchy = "created_at"
    ordering = ("-created_at",)

    readonly_fields = ("tweet_id", "tweet_url", "created_at")

    @admin.display(description="Tweet")
    def short_text(self, obj):
        return (obj.text[:50] + "…") if len(obj.text) > 50 else obj.text
