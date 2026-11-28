import copy

from django.conf import settings
from django.db import models
from django.utils.dateparse import parse_datetime

DEPARTURES = [("VNKT", "VNKT"), ("VNPR", "VNPR"), ("VNBW", "VNBW")]


class Sector(models.Model):
    name = models.CharField(max_length=40, unique=True)
    region = models.CharField(max_length=80, blank=True)
    taf_stations = models.CharField(max_length=500, blank=True, help_text="Space-separated ICAO codes used by Fetch TAF")

    def __str__(self):
        return self.name

    @property
    def stations(self):
        return self.taf_stations.split()


class Destination(models.Model):
    sector = models.ForeignKey(Sector, on_delete=models.CASCADE, related_name="destinations")
    iata = models.CharField(max_length=3)
    icao = models.CharField(max_length=4)

    class Meta:
        unique_together = ("sector", "icao")
        ordering = ["iata"]

    def __str__(self):
        return f"{self.iata} ({self.icao})"


class FlightNumber(models.Model):
    destination = models.ForeignKey(Destination, on_delete=models.CASCADE, related_name="flights")
    number = models.CharField(max_length=12)
    needs_check = models.BooleanField(default=False)

    class Meta:
        unique_together = ("destination", "number")
        ordering = ["number"]

    def __str__(self):
        return self.number


TEXT = ["flight_no", "destination", "departure", "current_weather", "metar", "taf", "sigmet", "forecast",
        "high_alt_forecast", "enroute_taf"]
IMAGES = ["satellite_image", "fax_chart", "sigwx_chart", "high_alt_chart"]
DATES = ["issue_date", "departure_time"]


class Folder(models.Model):
    DOM, INTL = "DOM", "INTL"
    NEW, APPROVED, REVERTED, EDITED = "new", "approved", "reverted", "edited"
    STATUS = [(NEW, "New-Entry"), (APPROVED, "Approved"), (REVERTED, "Reverted"), (EDITED, "Edited-Approved")]

    kind = models.CharField(max_length=4, choices=[(DOM, "Domestic"), (INTL, "International")])
    status = models.CharField(max_length=10, choices=STATUS, default=NEW)
    station = models.ForeignKey("accounts.Station", on_delete=models.PROTECT)
    issue_date = models.DateTimeField()
    sector = models.ForeignKey(Sector, null=True, blank=True, on_delete=models.SET_NULL)
    flight_no = models.CharField(max_length=20, blank=True)
    destination = models.CharField(max_length=60, blank=True)
    departure = models.CharField(max_length=4, choices=DEPARTURES, default="VNKT", blank=True)
    departure_time = models.DateTimeField(null=True, blank=True)
    current_weather = models.TextField(blank=True)
    metar = models.TextField(blank=True)
    taf = models.TextField(blank=True)
    sigmet = models.TextField(blank=True)
    forecast = models.TextField(blank=True)
    high_alt_forecast = models.TextField(blank=True)
    enroute_taf = models.TextField(blank=True)
    satellite_image = models.ImageField(upload_to="folders/", blank=True)
    fax_chart = models.ImageField(upload_to="folders/", blank=True)
    sigwx_chart = models.ImageField(upload_to="folders/", blank=True)
    high_alt_chart = models.ImageField(upload_to="folders/", blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    approved_label = models.CharField(max_length=160, blank=True)  # "Ram, Forecaster" at the moment of approval
    approved_at = models.DateTimeField(null=True, blank=True)
    revert_reason = models.CharField(max_length=255, blank=True)
    revert_comment = models.TextField(blank=True)
    deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=["kind", "status", "-created_at"])]

    @property
    def title(self):
        d = self.issue_date.strftime("%d %b %Y")
        return f"Domestic Folder for {d}" if self.kind == self.DOM else f"International Folder {self.flight_no} {d}"

    def snapshot(self):
        data = {f: getattr(self, f) or "" for f in TEXT}
        data.update({f: getattr(self, f).name or "" for f in IMAGES})
        data.update({f: (getattr(self, f).isoformat() if getattr(self, f) else "") for f in DATES})
        return data

    def latest_version(self):
        return self.versions.order_by("-number").first()

    def as_of(self, version):
        """A read-only copy showing a past approved version (what airlines see)."""
        c = copy.copy(self)
        for k, v in version.data.items():
            if k in DATES:
                setattr(c, k, parse_datetime(v) if v else None)
            elif k in IMAGES:
                getattr(c, k).name = v
            else:
                setattr(c, k, v)
        c.approved_label, c.approved_at = version.approved_label, version.at
        return c


class FolderVersion(models.Model):
    folder = models.ForeignKey(Folder, on_delete=models.CASCADE, related_name="versions")
    number = models.PositiveIntegerField()
    data = models.JSONField()
    approved_label = models.CharField(max_length=160, blank=True)
    by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-number"]
        unique_together = ("folder", "number")

    def changes_from(self, previous):
        if not previous:
            return ["First approved version"]
        return [f"{k.replace('_', ' ').title()} changed" for k, v in self.data.items() if previous.data.get(k) != v]


class FolderEvent(models.Model):
    folder = models.ForeignKey(Folder, on_delete=models.CASCADE, related_name="events")
    action = models.CharField(max_length=30)
    by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    by_name = models.CharField(max_length=120, blank=True)
    note = models.CharField(max_length=255, blank=True)
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["at", "pk"]
