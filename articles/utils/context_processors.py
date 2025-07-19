from django.conf import settings
# We have this so we can control to show the Google Analytics
# Debug or False or True. its in the Base template

def global_settings(request):
    return {
        'debug': settings.DEBUG
    }
