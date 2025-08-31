from django.shortcuts import render
from django.http import HttpResponseNotFound, HttpResponseRedirect
from django.shortcuts import get_object_or_404
from .models import Banner

def click_redirect(request, banner_id: int):
    banner = get_object_or_404(Banner, pk=banner_id, active=True)
    if not banner.link_url:
        return HttpResponseNotFound("No link configured for this banner.")
    banner.bump_click()
    return HttpResponseRedirect(banner.link_url)
