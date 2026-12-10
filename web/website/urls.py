"""
This reroutes from an URL to a python view-function/class.

The main web/urls.py includes these routes for all urls (the root of the url)
so it can reroute to all website pages.

"""

from django.urls import path

from evennia.web.website.urls import urlpatterns as evennia_website_urlpatterns

from web.website.views.karteneditor import karteneditor

# add patterns here
urlpatterns = [
    # der Karteneditor für das XYZGrid, nur für Builder (docs/karteneditor.md)
    path("karteneditor/", karteneditor, name="karteneditor"),
    path("karteneditor/<path:path>", karteneditor),
]

# read by Django
urlpatterns = urlpatterns + evennia_website_urlpatterns
