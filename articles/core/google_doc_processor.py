import os
import datetime
from django.conf import settings
from django.utils import timezone
from django.utils.text import slugify
from django.utils.html import strip_tags
from google.oauth2 import service_account
from googleapiclient.discovery import build

from articles.models import Article, Author, Category, ArticleCategory, Disclaimer
from django.utils.html import strip_tags



# 🔐 Credentials and scopes
SERVICE_ACCOUNT_FILE = os.path.join(settings.BASE_DIR, 'credentials', 'gcp-key.json')
SCOPES = ['https://www.googleapis.com/auth/documents.readonly']

def extract_doc_id(google_doc_url):
    parts = google_doc_url.split("/d/")
    if len(parts) < 2:
        return None
    return parts[1].split("/")[0]

from django.utils.html import strip_tags
# from articles.utils.link_policy import LinkPolicy  

def fetch_google_doc_data(google_doc_url):
    """
    Extract the first heading-style paragraph as the title,
    and convert the rest of the Google Doc content to HTML.
    """
    doc_id = extract_doc_id(google_doc_url)
    if not doc_id:
        raise ValueError("❌ Invalid Google Doc URL")

    credentials = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE, scopes=SCOPES
    )
    service = build("docs", "v1", credentials=credentials)
    doc = service.documents().get(documentId=doc_id).execute()

    content_parts = []
    extracted_title = None
    title_set = False

    # link_policy = LinkPolicy()

    for element in doc.get("body", {}).get("content", []):
        paragraph = element.get("paragraph")
        if not paragraph:
            continue

        # html = convert_paragraph_to_html(paragraph, link_policy).strip()
        html = convert_paragraph_to_html(paragraph).strip()
        # Use first HEADING or bold paragraph as title
        if not title_set:
            if paragraph.get("paragraphStyle", {}).get("namedStyleType", "").startswith("HEADING") or \
               any(el.get("textRun", {}).get("textStyle", {}).get("bold") for el in paragraph.get("elements", [])):
                extracted_title = strip_tags(html)
                title_set = True
                continue  # skip this heading from body

        if html:
            content_parts.append(html)

    return {
        "title": extracted_title or "Untitled",
        "content": "\n".join(content_parts).strip(),
        "cover_image_url": extract_image_url_from_doc(doc),
        "credentials": credentials, 
        "google_doc_id": doc_id, 
    }


def extract_image_url_from_doc(doc):
    inline_objects = doc.get("inlineObjects", {})
    for content in doc.get("body", {}).get("content", []):
        paragraph = content.get("paragraph")
        if not paragraph:
            continue
        for element in paragraph.get("elements", []):
            inline_obj_id = element.get("inlineObjectElement", {}).get("inlineObjectId")
            if inline_obj_id and inline_obj_id in inline_objects:
                image_source = inline_objects[inline_obj_id]["inlineObjectProperties"]["embeddedObject"]
                if "imageProperties" in image_source:
                    content_uri = image_source["imageProperties"].get("contentUri")
                    if content_uri:
                        return content_uri  # Use the first image
    return None



def convert_paragraph_to_html(paragraph, link_policy):
    html_parts = []

    for el in paragraph.get("elements", []):
        tr = el.get("textRun")
        if not tr:
            continue

        text = tr.get("content", "").replace("\n", "")
        style = tr.get("textStyle", {})

        if style.get("bold"):
            text = f"<strong>{text}</strong>"
        if style.get("italic"):
            text = f"<em>{text}</em>"

        if "link" in style:                    # ⬅️ new logic
            url = style["link"].get("url")
            if url:
                attrs = link_policy.attrs_for(url)
                text = f'<a href="{url}" {attrs}>{text}</a>'

        html_parts.append(text)

    combined = ''.join(html_parts).strip()
    if not combined:
        return ""

    style_type = paragraph.get("paragraphStyle", {}).get("namedStyleType", "")
    tag = {
        "QUOTE":      "blockquote",
        "HEADING_1":  "h2",
        "HEADING_2":  "h3",
        "HEADING_3":  "h4",
    }.get(style_type, "p")

    return f"<{tag}>{combined}</{tag}>"


def generate_unique_slug(base_title):
    base_slug = slugify(base_title)[:50]
    slug = base_slug
    counter = 1

    while Article.objects.filter(slug=slug).exists():
        suffix = f"-{counter}"
        slug = f"{base_slug[:50 - len(suffix)]}{suffix}"
        counter += 1

    return slug

from articles.core.image_handler import download_save_and_cleanup_image

def save_article_from_google_doc(doc_data, publish_time=None):
    title = doc_data["title"]
    content = doc_data["content"]
    google_doc_id = doc_data["google_doc_id"]
    
    # Use fallback title if needed
    if not title or title.lower() == "untitled":
        title = generate_fallback_title_from_content(content)

    author = Author.objects.get(name__iexact="Alexander")
    category = Category.objects.get(name__iexact="Altcoins")
    disclaimer = Disclaimer.objects.get(label__iexact="Sponsored")
    # 🚫 Skip if article with this Google Doc ID already exists
    if Article.objects.filter(google_doc_id=google_doc_id).exists():
        raise ValueError("Duplicate Google Doc – already saved.")
    
    article = Article.objects.create(
        slug=generate_unique_slug(title),
        title=title,
        content=content,
        publish_at=publish_time or timezone.now() + datetime.timedelta(minutes=1),
        author=author,
        published=False,
        social_media_push=True,
        disclaimer=disclaimer,
        google_doc_id=google_doc_id,
    )

    ArticleCategory.objects.create(article=article, category=category)

    # Attach cover image and metadata if provided
    if doc_data.get("cover_image_url") and doc_data.get("credentials"):
        result = download_save_and_cleanup_image(
            doc_data["cover_image_url"],
            article,
            doc_data["credentials"]
        )
        print(result)

    return article



def generate_fallback_title_from_content(content_html):
    """
    Extracts a reasonable title from the first heading or paragraph in HTML content.
    Falls back to the first 6–10 words if needed.
    """
    # Remove HTML tags to get plain text
    text = strip_tags(content_html).strip()

    if not text:
        return "Untitled"

    words = text.split()
    title_words = words[:10]  # Max 10 words
    fallback_title = " ".join(title_words).strip()
    return fallback_title if fallback_title else "Untitled"
