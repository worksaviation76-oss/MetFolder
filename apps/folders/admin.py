from django.contrib import admin
from .models import Destination, FlightNumber, Folder, Sector

admin.site.register([Sector, Destination, FlightNumber])


@admin.register(Folder)
class FolderAdmin(admin.ModelAdmin):
    list_display = ("pk", "kind", "issue_date", "flight_no", "destination", "status", "station", "deleted")
    list_filter = ("kind", "status", "station", "deleted")
