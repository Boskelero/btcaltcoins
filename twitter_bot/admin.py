from django.contrib import admin
from .models import TwitterBot, Tweet
from django.utils.text import slugify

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
        bot.save()


@admin.register(TwitterBot)
class TwitterBotAdmin(admin.ModelAdmin):
    list_display = ("name", "bot_rank", "description", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "slug")
    actions = [regenerate_slug]
    readonly_fields = ("slug",) 
    fieldsets = (
        (None, {
            "fields": ("name", "slug", "prompt", "is_active", "bot_rank", "description")
        }),
        ("Twitter Credentials", {
            "fields": ("consumer_key", "consumer_secret", "access_token", "access_token_secret", "bearer_token"),
            "classes": ("collapse",), 
        }),
    )



@admin.register(Tweet)
class TweetAdmin(admin.ModelAdmin):
    list_display = ("bot", "short_text", "tweet_url", "created_at")
    list_filter = ("bot",)
    search_fields = ("text", "tweet_url")

    def short_text(self, obj):
        return (obj.text[:50] + "...") if len(obj.text) > 50 else obj.text
    short_text.short_description = "Tweet"


