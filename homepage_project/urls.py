"""homepage_project URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.0/topics/http/urls/
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.views.static import serve as static_serve
from django.urls import re_path

from homepage import views as homepage_views


def favicon(request):
    """204 No Content for browsers that request /favicon.ico when none is served."""
    from django.http import HttpResponse
    return HttpResponse(status=204)


# Project product pages for apps that are also hosted inline.  These must come
# before the app includes so that /darknesses/ and /snesgems/ render the
# homepage product page (with a "Play Live Game" link) rather than jumping
# straight into the hosted web app.
urlpatterns = [
    path('admin/', admin.site.urls),
    path('darknesses/', homepage_views.product, {'project': 'darknesses'}, name='product_darknesses'),
    path('snesgems/', homepage_views.product, {'project': 'snesgems'}, name='product_snesgems'),
    # Hosted web apps (mounted under /play/ so they don't shadow the product pages)
    path('darknesses/play/', include('darknesses.urls')),
    path('snesgems/play/', include('snes.urls')),
    path('gangwar/play/', include('gangwar.urls')),
    path('wysiwyg/', include('wysiwyg.urls')),
    path('', include('homepage.urls')),
    path('favicon.ico', favicon),
]

# Serve static files directly through Django in development
if settings.DEBUG and 'runserver' not in __import__('sys').argv:
    urlpatterns += [
        re_path(
            r'^static/(?P<path>.*)$',
            static_serve,
            {'document_root': settings.STATIC_ROOT, 'show_indexes': False},
        ),
    ]