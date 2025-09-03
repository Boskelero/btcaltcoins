# help_desk/storage.py
from urllib.parse import quote
from django.conf import settings
from storages.backends.gcloud import GoogleCloudStorage

class HelpDeskVideoStorage(GoogleCloudStorage):
    """
    gs://<GS_MEDIA_BUCKET_NAME>/help-desk-videos/...
    Always returns a public, unsigned URL.
    """
    # If you have GS_QUERYSTRING_AUTH globally, this line prevents signing:
    querystring_auth = False

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("bucket_name",
            getattr(settings, "GS_MEDIA_BUCKET_NAME", None)
            or getattr(settings, "GS_BUCKET_NAME", None)
        )
        kwargs.setdefault("location", "help-desk-videos")
        kwargs.setdefault("file_overwrite", False)
        super().__init__(*args, **kwargs)

    def url(self, name):
        # Build a plain GCS URL and ensure location prefix is included
        name = name.lstrip("/")
        if self.location and not name.startswith(self.location + "/"):
            name = f"{self.location}/{name}"
        return f"https://storage.googleapis.com/{self.bucket_name}/{quote(name)}"
