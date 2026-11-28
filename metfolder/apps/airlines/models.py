from django.conf import settings
from django.db import models


class AirlineRequest(models.Model):
    TAKEOFF, DOM, INTL, DEMAND = "takeoff", "dom", "intl", "demand"
    KINDS = [(TAKEOFF, "Take Off Data"), (DOM, "Domestic MET Folder"), (INTL, "International MET Folder"), (DEMAND, "Demand Forecast")]
    # each request type has its own mandatory fields
    REQUIRED = {TAKEOFF: ["flight_no", "takeoff_time"], DOM: ["flight_no", "destination", "flight_time"],
                INTL: ["flight_no", "destination", "flight_time"], DEMAND: []}

    kind = models.CharField(max_length=10, choices=KINDS)
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="requests_made")
    station = models.ForeignKey("accounts.Station", on_delete=models.PROTECT)
    flight_no = models.CharField(max_length=20, blank=True)
    destination = models.CharField(max_length=60, blank=True)
    flight_time = models.DateTimeField(null=True, blank=True)
    takeoff_time = models.DateTimeField(null=True, blank=True)
    completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["completed", "-created_at"]

    def __str__(self):
        return f"{self.get_kind_display()} #{self.pk}"


class RequestPlace(models.Model):
    """Demand forecast request: any number of places per date."""
    request = models.ForeignKey(AirlineRequest, on_delete=models.CASCADE, related_name="places")
    date = models.DateField()
    place = models.CharField(max_length=80)


class TakeoffData(models.Model):
    PENDING, APPROVED = "pending", "approved"
    time = models.DateTimeField()
    qnh = models.PositiveIntegerField()
    wind = models.CharField(max_length=20)
    temperature = models.DecimalField(max_digits=4, decimal_places=1)
    rain = models.CharField(max_length=10)
    status = models.CharField(max_length=10, default=PENDING)
    request = models.ForeignKey(AirlineRequest, null=True, blank=True, on_delete=models.SET_NULL)
    station = models.ForeignKey("accounts.Station", on_delete=models.PROTECT)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    approved_label = models.CharField(max_length=160, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
