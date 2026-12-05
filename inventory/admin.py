from django.contrib import admin

from .models import Cable, Device, Interface, Prefix, Rack, Site

admin.site.register([Site, Rack, Device, Interface, Cable, Prefix])
admin.site.site_header = "Rackmap administration"
