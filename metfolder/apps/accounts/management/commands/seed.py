"""python manage.py seed  -> roles, stations, designations, sectors, flights, weather conditions, template."""
from django.core.management.base import BaseCommand

from apps.accounts.models import Designation, Role, Station
from apps.folders.models import Destination, FlightNumber, Sector
from apps.forecasts.models import ForecastTemplate, WeatherCondition

ROLES = [  # name, customer, forecast_only, daily, edit, delete, approve, manage_users
    ("Supervisor", 0, 0, 0, 1, 1, 1, 0), ("Forecaster", 0, 0, 0, 1, 1, 1, 0),
    ("Assistant Forecaster", 0, 0, 0, 1, 0, 1, 0), ("Airlines User", 1, 0, 1, 0, 0, 0, 0),
    ("Demand Forecaster", 1, 1, 0, 0, 0, 0, 0),
]
SECTORS = {  # Annex 2.1
    "East 1": ("North-North East Region", "VEPT VECC VGHS VMMC VGEG ZPPP ZUUU ZGGG ZLXY ZGSZ VHHH ZSNJ ZSPD ZBAA RKSI RKSS RJBB RJAA"),
    "East 2": ("South-South East Region", "VEPT VECC VGHS VGEG VYYY VTBU VTBS VTBD WMKK WMKL WMKA WMSA WSSS"),
    "West": ("Gulf Country, Africa & European Country", "VILK VIDP OPKC OPRN OMSJ OMDB OMAA OOMS OTBD OKKK OBBI OMRK OMDW LTFM LTBA HAAB OEDF"),
    "India": ("South Asia / Indian Region", "VIDP VILK VAAH VIJP VABB VIAG VEBN VOBL VECC VQPR VCBI"),
}
FLIGHTS = {  # Annex 2.2: sector -> (IATA, ICAO, [numbers]); '!' marks "needs checking"
    "West": [("DXB", "OMDB", "FZ-1134 FZ-540 FZ-1538 FZ-574 FZ-1596"), ("SHJ", "OMSJ", "G9-537 G9-531 G9-533 G9-1831 G9-1852"),
             ("KWI", "OKKK", "J9-1540 KU-394 KU-1392 J9-1542 KU-1394 KU-392 J9-540"), ("AUH", "OMAA", "3L-044 3L-1611"),
             ("IST", "LTFM", "TK-727 TK-4901"), ("ADD", "HAAB", "ET-8999 ET-8799 ET-8801"), ("DMM", "OEDF", "J9-3540")],
    "East 1": [("ICN", "RKSI", "KE-696"), ("KMG", "ZPPP", "MU-758 MU-9618"), ("CAN", "ZGGG", "CZ-6068 CZ-3068")],
    "East 2": [("DAC", "VGHS", "BG-374 BG-372"), ("BKK", "VTBS", "TG-320 TG-310 !TG-B77E"), ("DMK", "VTBD", "FD-183 SL-221"),
               ("KUL", "WMKK", "OD-183 MH-171 MH-115 OD-185 OD-181"), ("SIN", "WSSS", "SQ-441"), ("LGK", "WMKL", "QQE-858"), ("SZB", "WMSA", "RMF-187")],
    "India": [("DEL", "VIDP", "ET-8998 6E-1152 SG-42 6E-1154 6E-1156 !B3-773 ET-8699 !VT-CVV 6E-1162 6E-1254"),
              ("PBH", "VQPR", "KB-401 KB-4001 B3-774 B3-773 B3-772 KB-4003 !B3-7720 KB-403"), ("BOM", "VABB", "6E-1916 6E-1158"),
              ("BLR", "VOBL", "IX-873"), ("CMB", "VCBI", "UL-182"), ("VNS", "VEBN", "ICE-1214")],
}
CONDITIONS = ["Clear", "Partly cloudy", "Cloudy", "Light rain", "Moderate rain", "Heavy rain", "Thunderstorm", "Fog", "Haze", "Snow"]


class Command(BaseCommand):
    def handle(self, *a, **kw):
        for code, name, all_ in [("VNKT", "TIA Kathmandu", True), ("VNPR", "Pokhara", False), ("VNBW", "Bhairahawa", False)]:
            Station.objects.update_or_create(code=code, defaults={"name": name, "sees_all": all_})
        for d in ["Senior Meteorologist", "Meteorologist", "Forecaster", "Assistant Forecaster", "Airline Operator"]:
            Designation.objects.get_or_create(name=d)
        for n, c, fo, dr, e, d, ap, mu in ROLES:
            Role.objects.update_or_create(name=n, defaults=dict(is_customer=bool(c), forecast_only=bool(fo), daily_request_required=bool(dr),
                                          can_edit=bool(e), can_delete=bool(d), can_approve=bool(ap), can_manage_users=bool(mu)))
        for name, (region, aero) in SECTORS.items():
            s, _ = Sector.objects.update_or_create(name=name, defaults={"region": region, "taf_stations": aero})
            for iata, icao, nums in FLIGHTS[name]:
                dest, _ = Destination.objects.get_or_create(sector=s, icao=icao, defaults={"iata": iata})
                for n in nums.split():
                    FlightNumber.objects.get_or_create(destination=dest, number=n.lstrip("!"), defaults={"needs_check": n.startswith("!")})
        for c in CONDITIONS:
            WeatherCondition.objects.get_or_create(name=c)
        ForecastTemplate.objects.get_or_create(name="Standard demand forecast", defaults={
            "header_text": "Weather Forecast", "footer_text": "Issued by the Meteorological Forecasting Division", "is_default": True})
        self.stdout.write(self.style.SUCCESS("Seeded. Create your Super Administrator with: python manage.py createsuperuser"))
