from django.contrib import admin
from .models import AirlineRequest, RequestPlace, TakeoffData

admin.site.register([AirlineRequest, RequestPlace, TakeoffData])
