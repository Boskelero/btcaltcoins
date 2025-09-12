# articles/sitemaps.py
from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from django.utils import timezone
from django.db.models import Q

from .models import Article


class ArticlesSitemap(Sitemap):
    changefreq = "daily"
    priority = 0.8
    protocol = "https"

    def items(self):
        """
        Only published articles; exclude anything scheduled in the future.
        Adjust field names if yours differ.
        """
        qs = Article.objects.filter(published=True)
        # if you use publish_at for scheduling, exclude future-dated items
        if hasattr(Article, "publish_at"):
            now = timezone.now()
            qs = qs.filter(Q(publish_at__isnull=True) | Q(publish_at__lte=now))
        return qs

    def lastmod(self, obj: Article):
        # prefer updated_at, fall back to publish_at, then created_at
        for field in ("updated_at", "publish_at", "created_at"):
            if hasattr(obj, field):
                value = getattr(obj, field)
                if value:
                    return value
        return None

    def location(self, obj: Article):
        # Use your named URL for public article pages
        return reverse("articles:article_page", kwargs={"slug": obj.slug})


class StaticSitemap(Sitemap):
    priority = 0.5
    changefreq = "weekly"
    protocol = "https"

    def items(self):
        """
        Only include PUBLIC static pages here.
        Add/remove route names as appropriate for your site.
        """
        return [
            "articles:home_page",
            # "articles:privacy-policy",      # add if you want it indexed
            # "articles:terms-and-conditions",
            # "articles:editorial-policy",
        ]

    def location(self, item):
        return reverse(item)
