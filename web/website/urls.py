"""
This reroutes from an URL to a python view-function/class.

The main web/urls.py includes these routes for all urls (the root of the url)
so it can reroute to all website pages.

"""

from django.urls import path

from evennia.web.website.urls import urlpatterns as evennia_website_urlpatterns

from web.website.views.karteneditor import (
    api_map,
    api_maps,
    api_prototypes,
    api_publish,
    api_unknown,
    karteneditor,
)

# add patterns here
urlpatterns = [
    # der Karteneditor für das XYZGrid, nur für Builder (docs/karteneditor.md):
    # erst die Adressen, über die er Karten liest und speichert, dann seine
    # Seite und seine gebauten Dateien
    path("karteneditor/api/karten/", api_maps),
    path("karteneditor/api/karten/<str:name>/", api_map),
    path("karteneditor/api/karten/<str:name>/ins-spiel/", api_publish),
    path("karteneditor/api/prototypen/", api_prototypes),
    path("karteneditor/api/<path:rest>", api_unknown),
    path("karteneditor/", karteneditor, name="karteneditor"),
    path("karteneditor/<path:path>", karteneditor),
]

# read by Django
urlpatterns = urlpatterns + evennia_website_urlpatterns
