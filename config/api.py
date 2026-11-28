"""REST API for the Aviation mobile app: /api/v1/  (token auth)."""
from django.urls import path
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.decorators import api_view
from rest_framework.response import Response

from apps.accounts.permissions import scope_station
from apps.airlines.models import TakeoffData
from apps.folders.models import Folder


def _folder(f, customer):
    v = f.latest_version()
    shown = f.as_of(v) if (customer and v) else f
    return {"id": f.pk, "kind": f.kind, "title": shown.title, "issue_date": shown.issue_date, "flight_no": shown.flight_no,
            "destination": shown.destination, "departure": shown.departure, "departure_time": shown.departure_time,
            "metar": shown.metar, "taf": shown.taf, "sigmet": shown.sigmet, "forecast": shown.forecast,
            "enroute_taf": shown.enroute_taf, "current_weather": shown.current_weather,
            "approved_by": f.approved_label, "approved_at": f.approved_at}


@api_view(["GET"])
def folders(request):
    qs = scope_station(Folder.objects.filter(deleted=False), request.user)
    qs = qs.filter(status__in=[Folder.APPROVED, Folder.EDITED], versions__isnull=False).distinct()  # approved output only
    if request.GET.get("kind") in ("DOM", "INTL"):
        qs = qs.filter(kind=request.GET["kind"])
    return Response([_folder(f, request.user.is_customer) for f in qs.order_by("-approved_at")[:100]])


@api_view(["GET"])
def takeoff(request):
    qs = scope_station(TakeoffData.objects.filter(status="approved"), request.user).order_by("-time")[:220]
    return Response([{"time": t.time, "qnh": t.qnh, "wind": t.wind, "temperature": t.temperature, "rain": t.rain} for t in qs])


urlpatterns = [path("token/", obtain_auth_token), path("folders/", folders), path("takeoff/", takeoff)]
