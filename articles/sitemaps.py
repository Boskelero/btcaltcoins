# articles/sitemaps.py
from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from django.utils import timezone
from django.db.models import Q

from .models import Article


class ArticlesSitemap(Sitemap):
    changefreq = "daily"
    priority = 0.8
    protocol = "http"  # remove if you want it to match request scheme dynamically

    def items(self):
        """
        Include only published, indexable articles.
        Exclude anything scheduled in the future.
        """
        now = timezone.now()
        qs = (
            Article.objects
            .filter(
                published=True,
                google_index=True,             # respect your "indexable" toggle
            )
            .filter(Q(publish_at__isnull=True) | Q(publish_at__lte=now))
            .order_by("-publish_at", "-created_at")
        )
        return qs

    def lastmod(self, obj: Article):
        """
        Prefer publish_at when present, otherwise created_at.
        (You don't have updated_at on this model.)
        """
        return obj.publish_at or obj.created_at

    def location(self, obj: Article):
        """
        Use the model's canonical URL helper.
        """
        return obj.get_absolute_url()


class StaticSitemap(Sitemap):
    priority = 0.5
    changefreq = "weekly"
    protocol = "https"

    def items(self):
        # Only include public, indexable static routes here.
        return [
            "articles:home_page",
            # "articles:privacy",   # add your real names if you have them
            # "articles:terms",
        ]

    def location(self, item):
        return reverse(item)
