from django import forms
from django.utils import timezone

from apps.folders.forms import dt

from .models import AirlineRequest, TakeoffData


class RequestForm(forms.ModelForm):
    flight_time = dt("Flight time", required=False)
    takeoff_time = dt("Takeoff data time", required=False)

    class Meta:
        model = AirlineRequest
        fields = ["kind", "flight_no", "destination", "flight_time", "takeoff_time"]

    def __init__(self, *a, allowed, **kw):
        super().__init__(*a, **kw)
        self.fields["kind"].choices = [c for c in AirlineRequest.KINDS if c[0] in allowed]

    def clean(self):
        d = super().clean()
        for f in AirlineRequest.REQUIRED.get(d.get("kind"), []):
            if not d.get(f):
                self.add_error(f, "Required for this request type.")
        return d


class TakeoffForm(forms.ModelForm):
    time = dt("Takeoff time")

    class Meta:
        model = TakeoffData
        fields = ["time", "qnh", "wind", "temperature", "rain"]
        labels = {"qnh": "QNH (hPa)", "wind": "Wind direction & speed", "temperature": "Temperature (°C)", "rain": "Rain probability"}

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        if self.instance.pk:  # edit: show the stored LOCAL time, so the time never shifts on save
            self.initial["time"] = timezone.localtime(self.instance.time).strftime("%Y-%m-%dT%H:%M")
