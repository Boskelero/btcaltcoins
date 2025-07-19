from rest_framework.response import Response
import os, time
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.utils.timezone import now
from django.http import JsonResponse
from articles.models import Article, Author, User, ArticleCategory, Category
from rest_framework.decorators import api_view
from django.conf import settings  
from articles.socialMedia import telegrambot, tweet_post


API_SECRET_KEY = os.getenv('API_SECRET_KEY_SUPERBRAIN')

from datetime import timedelta
from django.utils.timezone import now
from django.http import JsonResponse
from rest_framework.decorators import api_view
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage

from articles.models import Article, Author, Category, ArticleCategory, Disclaimer



# ---------------------------------------------------------------------------
# 1.  One place to define the routing rules
# ---------------------------------------------------------------------------
CATEGORY_ROUTING = {
    #    db-category-name (case-insensitive) : {author, disclaimer}
    "news": {
        "author": "Alexander",
        "disclaimer": "Organic",          # e.g. “All views expressed…”
    },
    "editorial": {
        "author": "Benjamin",
        "disclaimer": "Sponsored",
    },
    "pr": {
        "author": "Cryptonic",
        "disclaimer": "Press release",    # e.g. “This is a paid press-release…”
    },
    # add more if you ever need:
    # "sponsored": {...},
}

# ---------------------------------------------------------------------------
# 2.  The view
# ---------------------------------------------------------------------------
@api_view(["POST"])
def receive_article(request):
    # ---------- Authorisation ----------
    if request.headers.get("Authorization") != f"Token {API_SECRET_KEY}":
        return JsonResponse({"error": "Unauthorized"}, status=401)

    try:
        # ---------- Required payload ----------
        slug             = request.data.get("slug")
        meta_title       = request.data.get("meta_title")
        meta_description = request.data.get("meta_description")
        title            = request.data.get("title")
        content          = request.data.get("content")
        raw_categories   = request.data.get("categories", "")
        is_featured      = str(request.data.get("is_featured", "")).lower() == "true"
        minutes_from_now = int(request.data.get("minutes_from_now", 0))

        # ----------  Determine author & disclaimer ----------
        category_list = [c.strip().lower() for c in raw_categories.split(",") if c.strip()]
        routing_key   = next((k for k in CATEGORY_ROUTING if k in category_list), None)

        if not routing_key:
            return JsonResponse(
                {"error": f"No routing rule for categories: {raw_categories}"},
                status=400
            )

        route_cfg  = CATEGORY_ROUTING[routing_key]
        author_obj = Author.objects.get(name=route_cfg["author"])
        try:
            disc_obj = Disclaimer.objects.get(label=route_cfg["disclaimer"])
        except Disclaimer.DoesNotExist:
            disc_obj = Disclaimer.objects.get(label="Sponsored")  # fallback

        # ---------- Cover image ----------
        file_path = None
        if "cover_image" in request.FILES:
            img = request.FILES["cover_image"]
            file_path = f"cover-images/ai/{img.name}"
            default_storage.save(file_path, ContentFile(img.read()))

        # ---------- Publish time ----------
        publish_at = now() + timedelta(minutes=minutes_from_now)

        # ---------- Create Article ----------
        article = Article.objects.create(
            slug=slug,
            meta_title=meta_title,
            meta_description=meta_description,
            title=title,
            content=content,
            author=author_obj,
            disclaimer=disc_obj,   #  ✅ here
            is_featured=is_featured,
            publish_at=publish_at,
        )

        # ---------- Categories ----------
        article.articlecategory_set.all().delete()
        for idx, name in enumerate(category_list):
            try:
                cat = Category.objects.get(name__iexact=name)
                ArticleCategory.objects.create(article=article, category=cat, order=idx)
            except Category.DoesNotExist:
                print(f"⚠️  Category '{name}' not found")

        # ---------- Social-push flag & image ----------
        if any(k in category_list for k in ("news", "editorial")):
            article.social_media_push = True
        if file_path:
            article.cover_image.name = file_path
        article.save()

        # ---------- Tags ----------
        raw_tags = request.data.get("tags", "")
        tag_list = [t.strip() for t in raw_tags.split(",") if t.strip()]
        if tag_list:
            article.tags.set(tag_list)

        # ---------- Response ----------
        url = f"https://www.cryptonic.co/article/{article.slug}/?token={article.preview_token}"
        return JsonResponse({"status": "success", "published_url": url}, status=201)

    except Author.DoesNotExist:
        return JsonResponse({"error": "Author not found"}, status=404)
    except Exception as e:
        return JsonResponse({"status": "error", "message": str(e)}, status=400)
