"""URL scheme: flat and human readable, one screen per route."""
from django.urls import path

from .views import auth, cables, devices, interfaces, prefixes, racks, sites
from .views.dashboard import dashboard

urlpatterns = [
    # auth
    path("login/", auth.login_view, name="login"),
    path("signup/", auth.signup_view, name="signup"),
    path("logout/", auth.logout_view, name="logout"),
    # dashboard
    path("", dashboard, name="dashboard"),
    # sites
    path("sites/", sites.site_list, name="site-list"),
    path("sites/new/", sites.site_create, name="site-create"),
    path("sites/<slug:slug>/", sites.site_detail, name="site-detail"),
    path("sites/<slug:slug>/edit/", sites.site_edit, name="site-edit"),
    path("sites/<slug:slug>/delete/", sites.site_delete, name="site-delete"),
    # racks
    path("racks/", racks.rack_list, name="rack-list"),
    path("racks/new/", racks.rack_create, name="rack-create"),
    path("racks/<int:pk>/", racks.rack_detail, name="rack-detail"),
    path("racks/<int:pk>/edit/", racks.rack_edit, name="rack-edit"),
    path("racks/<int:pk>/delete/", racks.rack_delete, name="rack-delete"),
    # devices
    path("devices/", devices.device_list, name="device-list"),
    path("devices/new/", devices.device_create, name="device-create"),
    path("devices/<int:pk>/", devices.device_detail, name="device-detail"),
    path("devices/<int:pk>/edit/", devices.device_edit, name="device-edit"),
    path("devices/<int:pk>/delete/", devices.device_delete, name="device-delete"),
    path("devices/<int:pk>/interfaces/new/", interfaces.interface_create, name="interface-create"),
    path("interfaces/<int:pk>/delete/", interfaces.interface_delete, name="interface-delete"),
    # cables
    path("cables/", cables.cable_list, name="cable-list"),
    path("cables/new/", cables.cable_create, name="cable-create"),
    path("cables/<int:pk>/delete/", cables.cable_delete, name="cable-delete"),
    # prefixes
    path("prefixes/", prefixes.prefix_list, name="prefix-list"),
    path("prefixes/new/", prefixes.prefix_create, name="prefix-create"),
    path("prefixes/<int:pk>/delete/", prefixes.prefix_delete, name="prefix-delete"),
]
