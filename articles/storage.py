# storage.py
from storages.backends.gcloud import GoogleCloudStorage
from django.conf import settings
from urllib.parse import quote

class CKEditorGCSStorage(GoogleCloudStorage):
    def __init__(self, *args, **kwargs):
        kwargs['bucket_name'] = settings.GS_MEDIA_BUCKET_NAME
        kwargs['location'] = 'CkEditor5-images'   # prefix folder
        kwargs['file_overwrite'] = False
        super().__init__(*args, **kwargs)

    def url(self, name):
        # ensure the location/prefix is present in the public URL
        name = name.lstrip("/")
        prefix = (self.location or "").strip("/")
        path = f"{prefix}/{name}" if prefix else name
        return f"https://storage.googleapis.com/{self.bucket_name}/{quote(path)}"


class MediaStorage(GoogleCloudStorage):
    bucket_name = settings.GS_MEDIA_BUCKET_NAME
    def url(self, name):
        name = name.lstrip("/")
        return f"https://storage.googleapis.com/{self.bucket_name}/{quote(name)}"


class StaticStorage(GoogleCloudStorage):
    def __init__(self, *args, **kwargs):
        kwargs['bucket_name'] = settings.GS_STATIC_BUCKET_NAME
        super().__init__(*args, **kwargs)
    def url(self, name):
        name = name.lstrip("/")
        return f"https://storage.googleapis.com/{self.bucket_name}/{quote(name)}"
