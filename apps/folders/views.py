import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.files.storage import default_storage
from django.db.models import Q
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.http import require_POST

from apps.accounts.listing import listing
from apps.accounts.permissions import approver_required, editor_required, scope_station, staff_required

from . import services, weather
from .forms import FolderForm
from .models import IMAGES, Destination, Folder, FlightNumber, Sector

KINDS = {"dom": Folder.DOM, "intl": Folder.INTL}
TABS = {"new": [Folder.NEW, Folder.EDITED], "approved": [Folder.APPROVED], "reverted": [Folder.REVERTED]}


def _qs(user):
    qs = scope_station(Folder.objects.filter(deleted=False), user)
    if user.is_customer:  # airlines only ever see approved folders (latest approved version)
        qs = qs.filter(status__in=[Folder.APPROVED, Folder.EDITED], versions__isnull=False).distinct()
    return qs


def _get(user, pk):
    return get_object_or_404(_qs(user), pk=pk)


@login_required
def folder_list(request, kind):
    if kind not in KINDS:
        raise Http404
    user = request.user
    qs = _qs(user).filter(kind=KINDS[kind])
    tab = "approved" if user.is_customer else request.GET.get("tab", "new")
    qs = qs if user.is_customer else qs.filter(status__in=TABS.get(tab, TABS["new"]))
    field = "approved_at" if tab == "approved" else "created_at"
    nm = lambda u: u.display_name if u else "-"
    cols = [("#", lambda o: o.pk), ("Date", lambda o: timezone.localtime(getattr(o, field) or o.created_at).strftime("%Y-%m-%d %H:%M")),
            ("Title", lambda o: o.title), ("Destination", lambda o: o.destination), ("Created by", lambda o: nm(o.created_by)),
            ("Approved by", lambda o: o.approved_label or "-"), ("Status", lambda o: o.get_status_display())]
    ctx, resp = listing(request, qs.select_related("created_by", "updated_by", "approved_by"), field, cols, f"{kind}-folders")
    if resp:
        return resp
    ctx.update(kind=kind, tab=tab, tabs=[("new", "New entry"), ("approved", "Approved"), ("reverted", "Reverted")],
               field=field, title="International Folder" if kind == "intl" else "Domestic Folder")
    return render(request, "folders/list.html", ctx)


@editor_required
def folder_edit(request, kind=None, pk=None):
    user = request.user
    folder = None
    if pk:
        folder = get_object_or_404(scope_station(Folder.objects.filter(deleted=False), user), pk=pk)
        k = folder.kind
    else:
        if kind not in KINDS:
            raise Http404
        k = KINDS[kind]
        if not user.can_sign:
            messages.error(request, "Add your full name and signature in Profile first.")
            return redirect("profile")
    form = FolderForm(request.POST or None, request.FILES or None, instance=folder, kind=k)
    if request.method == "POST" and form.is_valid():
        f = form.save(commit=False)
        for img in IMAGES:  # "Remove" tickboxes from the drag-and-drop widget
            if request.POST.get(f"remove_{img}") and img not in request.FILES:
                setattr(f, img, "")
        if folder is None:
            f.kind, f.station, f.created_by, f.status = k, user.station, user, Folder.NEW
            act = "created"
        else:
            was = folder.status
            f.status = {Folder.APPROVED: Folder.EDITED, Folder.REVERTED: Folder.NEW}.get(was, was)
            act = "resubmitted" if was == Folder.REVERTED else "edited"
        f.updated_by = user
        f.save()
        services.record(f, act, user)
        messages.success(request, "Saved. Review the folder, then approve it.")
        return redirect("folder_review", pk=f.pk)
    return render(request, "folders/form.html", {"form": form, "folder": folder, "kind": "intl" if k == Folder.INTL else "dom",
                                                 "sectors": Sector.objects.all(), "images": IMAGES})


PRINT_SECTIONS = {Folder.DOM: ["metar", "taf", "sigmet", "forecast", "high_alt_forecast", "satellite", "fax", "high_alt_chart"],
                  Folder.INTL: ["weather", "taf", "satellite", "fax", "sigwx"]}


def _print_ctx(request, folder):
    g = request.GET
    paper = g.get("paper", "A4") if g.get("paper") in ("A4", "A3") else "A4"
    orient = "landscape" if g.get("orient") == "landscape" else "portrait"
    margin = "8mm" if g.get("margin") == "narrow" else "18mm"
    hide = (set(PRINT_SECTIONS[folder.kind]) - set(g.getlist("show"))) if g.get("apply") else set()
    shown = folder
    if request.user.is_customer:
        shown = folder.as_of(folder.latest_version())
    return {"f": shown, "folder": folder, "paper": paper, "orient": orient, "margin": margin, "hide": hide,
            "sections": PRINT_SECTIONS[folder.kind], "qs": g.urlencode(), "sel": {"paper": paper, "orient": orient, "margin": g.get("margin", "normal")}}


@login_required
def folder_review(request, pk):
    folder = _get(request.user, pk)
    ctx = _print_ctx(request, folder)
    ctx["can_decide"] = request.user.can_approve and folder.status in (Folder.NEW, Folder.EDITED) and not request.user.is_customer
    return render(request, "folders/review.html", ctx)


@login_required
def folder_pdf(request, pk):
    folder = _get(request.user, pk)
    html = render_to_string("folders/print.html", _print_ctx(request, folder), request)
    try:
        from weasyprint import HTML
    except ImportError:  # pragma: no cover
        return HttpResponse("PDF engine not installed (pip install weasyprint). Use Print instead.", status=501)
    pdf = HTML(string=html, base_url=request.build_absolute_uri("/")).write_pdf()
    r = HttpResponse(pdf, content_type="application/pdf")
    r["Content-Disposition"] = f'attachment; filename="{folder.kind.lower()}-folder-{folder.pk}.pdf"'
    return r


@require_POST
@approver_required
def folder_approve(request, pk):
    folder = get_object_or_404(scope_station(Folder.objects.filter(deleted=False), request.user), pk=pk)
    err = services.approve(folder, request.user)
    messages.error(request, f"Not approved: {err}") if err else messages.success(request, "Approved.")
    return redirect("folder_list", kind="intl" if folder.kind == Folder.INTL else "dom")


@require_POST
@approver_required
def folder_revert(request, pk):
    folder = get_object_or_404(scope_station(Folder.objects.filter(deleted=False), request.user), pk=pk)
    err = services.revert(folder, request.user, request.POST.get("reason", ""), request.POST.get("comment", ""))
    messages.error(request, err) if err else messages.success(request, "Sent back to the author.")
    return redirect("folder_list", kind="intl" if folder.kind == Folder.INTL else "dom")


@require_POST
@approver_required
def bulk_approve(request):
    done, bad = 0, []
    for f in scope_station(Folder.objects.filter(pk__in=request.POST.getlist("ids"), deleted=False), request.user):
        err = services.approve(f, request.user)
        done += not err
        if err:
            bad.append(f"#{f.pk}: {err}")
    messages.success(request, f"{done} folder(s) approved.")
    for b in bad:
        messages.error(request, b)
    return redirect(request.META.get("HTTP_REFERER") or "dashboard")


@require_POST
@editor_required
def folder_duplicate(request, pk):
    src = get_object_or_404(scope_station(Folder.objects.filter(deleted=False, status=Folder.APPROVED), request.user), pk=pk)
    snap = src.snapshot()
    new = Folder(kind=src.kind, station=request.user.station, issue_date=timezone.now(), sector=src.sector,
                 created_by=request.user, updated_by=request.user, status=Folder.NEW)
    for k, v in snap.items():
        if k in ("issue_date", "departure_time"):
            continue
        if k in IMAGES:
            getattr(new, k).name = v  # same stored file, no copy needed
        else:
            setattr(new, k, v)
    new.save()
    services.record(new, "created", request.user, f"duplicated from #{src.pk}")
    messages.success(request, "Duplicated into New entry.")
    return redirect("folder_edit", pk=new.pk)


@require_POST
@login_required
def folder_delete(request, pk):
    if not request.user.can_delete:
        raise PermissionDenied
    f = get_object_or_404(scope_station(Folder.objects.filter(deleted=False), request.user), pk=pk)
    kind = "intl" if f.kind == Folder.INTL else "dom"
    if f.status in (Folder.NEW, Folder.REVERTED):
        f.delete()
    else:  # approved folders are soft-deleted, kept in the database
        f.deleted = True
        f.save(update_fields=["deleted"])
        services.record(f, "deleted", request.user)
    messages.success(request, "Deleted.")
    return redirect("folder_list", kind=kind)


@staff_required
def folder_history(request, pk):
    folder = get_object_or_404(scope_station(Folder.objects.filter(deleted=False), request.user), pk=pk)
    versions = list(folder.versions.order_by("number"))
    rows = [(v, v.changes_from(versions[i - 1] if i else None)) for i, v in enumerate(versions)]
    return render(request, "folders/history.html", {"folder": folder, "rows": reversed(rows), "events": folder.events.all()})


@editor_required
def bulk_create(request):
    """International: shared fields once, one row per flight, each row becomes its own New-entry folder."""
    user = request.user
    if request.method == "POST":
        p = request.POST
        issue = parse_datetime(p.get("issue_date", ""))
        sector = Sector.objects.filter(pk=p.get("sector")).first()
        rows = [r for r in zip(p.getlist("dep_time"), p.getlist("destination"), p.getlist("flight_no")) if r[1] and r[2]]
        if not (issue and sector and rows and user.can_sign):
            messages.error(request, "Choose a route, an issue date and at least one flight (and add your signature in Profile).")
        else:
            shared = {i: default_storage.save(f"folders/{request.FILES[i].name}", request.FILES[i]) for i in IMAGES if request.FILES.get(i)}
            made = 0
            for t, dest, fn in rows:
                dep_time = parse_datetime(t)
                f = Folder(kind=Folder.INTL, station=user.station, sector=sector, issue_date=issue, flight_no=fn, destination=dest,
                           departure=p.get("departure", "VNKT"), departure_time=dep_time, current_weather=p.get("current_weather", ""),
                           enroute_taf=p.get("enroute_taf", ""), created_by=user, updated_by=user)
                for k, path in shared.items():
                    getattr(f, k).name = path
                f.save()
                services.record(f, "created", user, "bulk")
                made += 1
            messages.success(request, f"{made} folders created in New entry. Tick them and use Approve selected.")
            return redirect("folder_list", kind="intl")
    from .forms import FolderForm
    return render(request, "folders/bulk.html", {"sectors": Sector.objects.all(), "form": FolderForm(kind=Folder.INTL)})


# ---- JSON helpers used by the forms ----
@staff_required
def api_route(request, pk):
    s = get_object_or_404(Sector, pk=pk)
    return JsonResponse({"taf": s.stations, "destinations": [
        {"label": str(d), "flights": [f.number for f in d.flights.all()]} for d in s.destinations.prefetch_related("flights")]})


@staff_required
def api_weather(request):
    kind = "metar" if request.GET.get("kind") == "metar" else "taf"
    stations = request.GET.get("icao", "").split(",")
    if request.GET.get("sector"):
        stations = get_object_or_404(Sector, pk=request.GET["sector"]).stations
    return JsonResponse({"text": weather.fetch_many(kind, [s for s in stations if s.strip()])})


@staff_required
def sectors(request):
    """Sectors & Flights master data, maintained from the UI by users who may edit."""
    if request.method == "POST":
        if not request.user.can_edit:
            raise PermissionDenied
        p, a = request.POST, request.POST.get("action")
        if a == "add_dest":
            Destination.objects.get_or_create(sector_id=p["sector"], icao=p["icao"].upper().strip(), defaults={"iata": p["iata"].upper().strip()})
        elif a == "del_dest":
            Destination.objects.filter(pk=p["id"]).delete()
        elif a == "add_flight":
            FlightNumber.objects.get_or_create(destination_id=p["dest"], number=p["number"].upper().strip())
        elif a == "del_flight":
            FlightNumber.objects.filter(pk=p["id"]).delete()
        elif a == "ok_flight":
            FlightNumber.objects.filter(pk=p["id"]).update(needs_check=False)
        elif a == "taf":
            Sector.objects.filter(pk=p["sector"]).update(taf_stations=p["stations"].upper())
        return redirect("sectors")
    return render(request, "folders/sectors.html", {"sectors": Sector.objects.prefetch_related("destinations__flights")})
