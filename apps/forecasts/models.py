from django.conf import settings
from django.db import models


class WeatherCondition(models.Model):
    """Super Admin links one icon to each condition; forecasters never pick icons by hand."""
    name = models.CharField(max_length=60, unique=True)
    icon = models.ImageField(upload_to="icons/", blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class ForecastTemplate(models.Model):
    """Master template: editable only by the Super Administrator (Django admin)."""
    name = models.CharField(max_length=80, unique=True)
    header_text = models.CharField(max_length=160, default="Weather Forecast")
    footer_text = models.CharField(max_length=255, blank=True)
    default_days = models.PositiveSmallIntegerField(default=3)
    is_default = models.BooleanField(default=False)

    def __str__(self):
        return self.name


class DemandForecast(models.Model):
    PENDING, APPROVED = "pending", "approved"
    title = models.CharField(max_length=160)
    request = models.ForeignKey("airlines.AirlineRequest", null=True, blank=True, on_delete=models.SET_NULL)
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="forecasts_received")
    template = models.ForeignKey(ForecastTemplate, null=True, blank=True, on_delete=models.SET_NULL)
    station = models.ForeignKey("accounts.Station", on_delete=models.PROTECT)
    status = models.CharField(max_length=10, default=PENDING)
    # {"days":[{"date":"2026-11-30","places":[{"name":"Pokhara","min":"8","max":"21",
    #   "slots":{"M":{"cloud":"Clear","sig":"","rain":"0%"},"A":{...},"E":{...}}}]}]}   (max 7 days)
    data = models.JSONField(default=dict)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    approved_label = models.CharField(max_length=160, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class ForecastEmail(models.Model):
    forecast = models.ForeignKey(DemandForecast, on_delete=models.CASCADE, related_name="emails")
    sent_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    recipients = models.TextField()
    send_as = models.CharField(max_length=3, default="bcc")
    subject = models.CharField(max_length=200)
    message = models.TextField()
    ok = models.BooleanField(default=False)
    pdf = models.FileField(upload_to="forecast_pdfs/", blank=True)
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-sent_at"]
