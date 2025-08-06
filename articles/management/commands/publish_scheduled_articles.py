import time
from django.core.management.base import BaseCommand
from django.utils import timezone
from articles.models import Article
from articles.socialMedia import telegrambot, tweet_post

class Command(BaseCommand):
    help = 'Publish scheduled articles'

    def handle(self, *args, **kwargs):
        now = timezone.now()
        scheduled_articles = Article.objects.filter(published=False, publish_at__lte=now)
        for article in scheduled_articles:
            if article.social_media_push:
                article_tags = [tag.name for tag in article.tags.all()]
                telegrambot(
                    article.slug,
                    article.title,
                    article.preview_35,
                    article.cover_image.url if article.cover_image else None,
                    article_tags
                )

                time.sleep(15)

                tweet_post(
                    article.slug,
                    article.title,
                    article.preview_35,
                    article.cover_image.url if article.cover_image else None,
                    article_tags
                )

            article.published = True
            article.save()
        self.stdout.write(f"Successfully published {scheduled_articles.count()} articles")
