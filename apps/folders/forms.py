import bleach
from django import forms

from .models import Folder, Sector

ALLOWED = ["p", "br", "strong", "b", "em", "i", "u", "s", "sub", "sup", "ul", "ol", "li", "table", "thead", "tbody",
           "tr", "td", "th", "h2", "h3", "h4", "blockquote", "pre", "span", "a", "figure"]
DT = {"type": "datetime-local"}
FMT = ["%Y-%m-%dT%H:%M"]


def dt(label, required=True):
    return forms.DateTimeField(label=label, required=required, input_formats=FMT,
                               widget=forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs=DT))


class FolderForm(forms.ModelForm):
    issue_date = dt("Issue date")
    departure_time = dt("Departure time", required=False)

    class Meta:
        model = Folder
        fields = ["issue_date", "sector", "flight_no", "destination", "departure", "departure_time", "current_weather",
                  "metar", "taf", "sigmet", "forecast", "high_alt_forecast", "enroute_taf",
                  "satellite_image", "fax_chart", "sigwx_chart", "high_alt_chart"]
        widgets = {k: forms.Textarea(attrs={"rows": 5}) for k in ("metar", "taf", "sigmet", "forecast", "high_alt_forecast")}

    def __init__(self, *a, kind, **kw):
        super().__init__(*a, **kw)
        self.kind = kind
        keep = {Folder.DOM: ["issue_date", "metar", "taf", "sigmet", "forecast", "high_alt_forecast", "satellite_image",
                             "fax_chart", "high_alt_chart"],
                Folder.INTL: ["issue_date", "sector", "flight_no", "destination", "departure", "departure_time",
                              "current_weather", "enroute_taf", "satellite_image", "fax_chart", "sigwx_chart"]}[kind]
        for f in list(self.fields):
            if f not in keep:
                del self.fields[f]
        if kind == Folder.INTL:
            for f in ("sector", "flight_no", "destination", "departure", "departure_time"):
                self.fields[f].required = True
            self.fields["sector"].queryset = Sector.objects.all()
            self.fields["sector"].label = "Route"
            self.fields["sector"].empty_label = "Select route"

    def clean(self):
        d = super().clean()
        for f in ("current_weather", "enroute_taf"):
            if d.get(f):
                d[f] = bleach.clean(d[f], tags=ALLOWED, attributes={"a": ["href"], "td": ["colspan", "rowspan"]}, strip=True)
        return d
