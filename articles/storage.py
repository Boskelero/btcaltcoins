# storage.py
from storages.backends.gcloud import GoogleCloudStorage
from django.contrib.staticfiles.storage import ManifestFilesMixin
from django.conf import settings
from urllib.parse import quote

class CKEditorGCSStorage(GoogleCloudStorage):
    def __init__(self, *args, **kwargs):
        kwargs['bucket_name'] = settings.GS_MEDIA_BUCKET_NAME
        kwargs['location'] = 'CkEditor5-images'   # prefix folder
        kwargs['file_overwrite'] = False
        super().__init__(*args, **kwargs)

    def url(self, name):
        name = name.lstrip("/")
        prefix = (self.location or "").strip("/")
        path = f"{prefix}/{name}" if prefix else name
        return f"https://storage.googleapis.com/{self.bucket_name}/{quote(path)}"

class MediaStorage(GoogleCloudStorage):
    bucket_name = settings.GS_MEDIA_BUCKET_NAME
    def url(self, name):
        name = name.lstrip("/")
        return f"https://storage.googleapis.com/{self.bucket_name}/{quote(name)}"

# (These are useful for PROD; dev won’t use them but keeping them is fine)
class StaticStorage(GoogleCloudStorage):
    bucket_name = settings.GS_STATIC_BUCKET_NAME
    default_acl = None
    file_overwrite = True
    object_parameters = {"cache_control": "no-cache, max-age=0, must-revalidate"}
    def url(self, name):
        name = name.lstrip("/")
        return f"https://storage.googleapis.com/{self.bucket_name}/{quote(name)}"

class GCSManifestStaticStorage(ManifestFilesMixin, GoogleCloudStorage):
    bucket_name = settings.GS_STATIC_BUCKET_NAME
    default_acl = None
    file_overwrite = True
    object_parameters = {"cache_control": "public, max-age=31536000, immutable"}
    def url(self, name):
        name = name.lstrip("/")
        return f"https://storage.googleapis.com/{self.bucket_name}/{quote(name)}"
