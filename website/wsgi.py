import os
from django.core.wsgi import get_wsgi_application

# Choose dev or prod based on an environment variable
env_setting = os.getenv("DJANGO_ENV", "dev")  # Default to "dev"
os.environ.setdefault('DJANGO_SETTINGS_MODULE', f'website.settings.{env_setting}')

application = get_wsgi_application()