from collections import Counter, defaultdict
from datetime import datetime, time, timedelta

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone

from apps.accounts.listing import export
from apps.accounts.models import User
from apps.accounts.permissions import scope_station, staff_required
from apps.airlines.models import AirlineRequest, TakeoffData
from apps.folders.models import Folder, FolderEvent
from apps.forecasts.models import DemandForecast


def _key(dt, g):
    d = timezone.localtime(dt)
    if g == "week":
        y, w, _ = d.isocalendar()
        return f"{y}-W{w:02d}"
    if g == "half":
        return f"{d.year}-H{1 if d.month <= 6 else 2}"
    return f"{d:%Y}" if g == "year" else f"{d:%Y-%m}"


@staff_required
def monitoring(request):
    g = request.GET.get("group", "month")
    today = timezone.localdate()
    parse = lambda v, dflt: timezone.make_aware(datetime.strptime(v, "%Y-%m-%d")) if v else dflt
    try:
        d_from = parse(request.GET.get("from"), timezone.make_aware(datetime.combine(today - timedelta(days=30), time.min)))
        d_to = parse(request.GET.get("to"), timezone.make_aware(datetime.combine(today, time.min))) + timedelta(days=1)
    except ValueError:
        d_from, d_to = timezone.now() - timedelta(days=30), timezone.now()
    u = request.user
    rng = lambda qs, f="created_at": scope_station(qs, u).filter(**{f + "__gte": d_from, f + "__lt": d_to})
    folders = list(rng(Folder.objects.filter(deleted=False)))
    takeoffs, fcs, reqs = list(rng(TakeoffData.objects.all())), list(rng(DemandForecast.objects.all())), list(rng(AirlineRequest.objects.all()))

    per = defaultdict(Counter)
    for f in folders:
        per[f.created_by_id]["folders_created"] += 1
        if f.approved_by_id and d_from <= f.approved_at < d_to:
            per[f.approved_by_id]["folders_approved"] += 1
    for t in takeoffs:
        per[t.created_by_id]["takeoff_created"] += 1
        if t.approved_by_id:
            per[t.approved_by_id]["takeoff_approved"] += 1
    for x in fcs:
        per[x.created_by_id]["forecasts_created"] += 1
        if x.approved_by_id:
            per[x.approved_by_id]["forecasts_approved"] += 1
    ev = scope_station(FolderEvent.objects.filter(at__gte=d_from, at__lt=d_to, action__in=["reverted", "edited"]), u, "folder__station")
    for e in ev:
        per[e.by_id]["reverts" if e.action == "reverted" else "edits"] += 1
    names = {x.pk: x.display_name for x in User.objects.filter(pk__in=[k for k in per if k])}
    cols = ["folders_created", "folders_approved", "takeoff_created", "takeoff_approved", "forecasts_created", "forecasts_approved", "reverts", "edits"]
    person = [[names.get(k, "(removed)")] + [c[x] for x in cols] for k, c in sorted(per.items(), key=lambda kv: names.get(kv[0], ""))]
    person.append(["TOTAL"] + [sum(r[i + 1] for r in person) for i in range(len(cols))])

    periods = defaultdict(Counter)
    for f in folders:
        periods[_key(f.created_at, g)]["Domestic folders" if f.kind == Folder.DOM else "International folders"] += 1
    for t in takeoffs:
        periods[_key(t.created_at, g)]["Takeoff data"] += 1
    for x in fcs:
        periods[_key(x.created_at, g)]["Demand forecasts"] += 1
    for r in reqs:
        periods[_key(r.created_at, g)]["Airline requests"] += 1
    pcols = ["Domestic folders", "International folders", "Takeoff data", "Demand forecasts", "Airline requests"]
    period = [[k] + [c[x] for x in pcols] for k, c in sorted(periods.items())]

    rq = defaultdict(Counter)
    for r in reqs:
        rq[r.requester.display_name][r.get_kind_display()] += 1
    kinds = [k for _, k in AirlineRequest.KINDS]
    requests_t = [[n] + [c[k] for k in kinds] for n, c in sorted(rq.items())]

    tables = {"person": (["Person"] + cols, person), "period": (["Period"] + pcols, period), "requests": (["Requester"] + kinds, requests_t)}
    t = request.GET.get("table")
    if t in tables and request.GET.get("export") in ("csv", "xlsx"):
        head, rows = tables[t]
        return export([head] + rows, request.GET["export"], f"report-{t}")
    return render(request, "reports/monitoring.html", {"tables": tables, "g": g, "groups": [("week", "Week"), ("month", "Month"), ("half", "Half-year"), ("year", "Year")], "d_from": d_from.date().isoformat(),
                                                       "d_to": (d_to - timedelta(days=1)).date().isoformat()})
