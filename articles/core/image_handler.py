import os
import requests
from urllib.parse import urlparse
from django.core.files.base import ContentFile
from django.core.files.temp import NamedTemporaryFile

from google.auth.transport.requests import Request as GoogleRequest
from django.core.files.base import ContentFile

# Google Doc processor use this to take the image from the Google doc.

def download_save_and_cleanup_image(image_url, article, credentials):
    try:
        # Refresh credentials if needed
        if credentials.expired and credentials.refresh_token:
            credentials.refresh(GoogleRequest())

        # Authenticated download
        auth_headers = {"Authorization": f"Bearer {credentials.token}"}
        response = requests.get(image_url, headers=auth_headers)

        if response.status_code != 200:
            return f"⚠️ Failed to fetch image. Status code: {response.status_code}"

        filename = os.path.basename(urlparse(image_url).path) or "cover.jpg"
        article.cover_image.save(filename, ContentFile(response.content), save=True)

        return f"✅ Image saved: {filename}"
    except Exception as e:
        return f"❌ Error during image download: {str(e)}"
