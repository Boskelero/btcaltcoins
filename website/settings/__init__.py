import os

env_setting = os.environ.get('DJANGO_SETTINGS_MODULE')

if not env_setting:
    # Fallback default: development
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'website.settings.dev')
