import json
import re

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.files.base import ContentFile
from django.core.mail import EmailMessage
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.listing import listing
from apps.accounts.models import notify
from apps.accounts.permissions import approver_required, editor_required, scope_station, staff_required
from apps.airlines.models import AirlineRequest

from .models import DemandForecast, ForecastEmail, ForecastTemplate, WeatherCondition

SLOTS = ("M", "A", "E")


def _visible(user):
    qs = scope_station(DemandForecast.objects.all(), user)
    if user.is_customer:  # each requester sees only their own approved forecasts
        qs = DemandForecast.objects.filter(requester=user, status=DemandForecast.APPROVED)
    return qs


def clean_data(raw, allowed):
    """Validate the day-wise payload: max 7 days, variable places per day, M/A/E slots, one min/max per place."""
    days = (raw or {}).get("days", [])[:7]
    out = []
    for d in days:
        places = []
        for p in d.get("places", []):
            name = str(p.get("name", "")).strip()[:80]
            if not name:
                continue
            slots = {}
            for s in SLOTS:
                x = (p.get("slots") or {}).get(s, {})
                cloud = str(x.get("cloud", "")).strip()
                slots[s] = {"cloud": cloud if cloud in allowed else "", "sig": str(x.get("sig", "")).strip()[:120],
                            "rain": str(x.get("rain", "")).strip()[:10]}
            places.append({"name": name, "min": str(p.get("min", "")).strip()[:6], "max": str(p.get("max", "")).strip()[:6], "slots": slots})
        out.append({"date": str(d.get("date", ""))[:10], "places": places})
    return {"days": out}


def _with_icons(fc):
    icons = {c.name: (c.icon.url if c.icon else "") for c in WeatherCondition.objects.all()}
    days = json.loads(json.dumps(fc.data.get("days", [])))
    for d in days:
        for p in d["places"]:
            for s in p["slots"].values():
                s["icon"] = icons.get(s["cloud"], "")
    return days


@login_required
def forecast_list(request):
    qs = _visible(request.user).select_related("created_by", "request")
    cols = [("#", lambda o: o.pk), ("Title", lambda o: o.title), ("Request", lambda o: o.request_id or "-"),
            ("Created by", lambda o: o.created_by.display_name if o.created_by else "-"), ("Status", lambda o: o.status),
            ("Created", lambda o: timezone.localtime(o.created_at).strftime("%Y-%m-%d %H:%M"))]
    ctx, resp = listing(request, qs, "created_at", cols, "demand-forecasts")
    return resp or render(request, "forecasts/list.html", ctx)


@editor_required
def forecast_edit(request, pk=None):
    user = request.user
    fc = get_object_or_404(scope_station(DemandForecast.objects.all(), user), pk=pk) if pk else None
    conditions = list(WeatherCondition.objects.values_list("name", flat=True))
    if request.method == "POST":
        try:
            data = clean_data(json.loads(request.POST.get("data", "{}")), set(conditions))
        except ValueError:
            data = None
        title = request.POST.get("title", "").strip()
        if not title or not data or not data["days"] or not any(d["places"] for d in data["days"]):
            messages.error(request, "Enter a title and at least one day with one place.")
        else:
            if fc is None:
                req = AirlineRequest.objects.filter(pk=request.POST.get("request_id") or None, kind=AirlineRequest.DEMAND).first()
                fc = DemandForecast(station=user.station, created_by=user, request=req, requester=req.requester if req else None)
            fc.title, fc.data = title, data
            fc.template = ForecastTemplate.objects.filter(pk=request.POST.get("template") or None).first()
            if fc.status == DemandForecast.APPROVED:  # editing an approved forecast needs approval again
                fc.status = DemandForecast.PENDING
            fc.save()
            messages.success(request, "Saved. An Admin can now approve it.")
            return redirect("forecast_view", pk=fc.pk)
    initial = fc.data if fc else {"days": [{"date": timezone.localdate().isoformat(), "places": []}]}
    req = None
    if not fc and request.GET.get("request"):  # from a Demand request: pre-fill title, dates and places
        req = get_object_or_404(scope_station(AirlineRequest.objects.all(), user), pk=request.GET["request"], kind=AirlineRequest.DEMAND)
        by_date = {}
        for pl in req.places.all():
            by_date.setdefault(pl.date.isoformat(), []).append(pl.place)
        blank = {s: {"cloud": "", "sig": "", "rain": ""} for s in SLOTS}
        initial = {"days": [{"date": d, "places": [{"name": n, "min": "", "max": "", "slots": blank} for n in names]}
                            for d, names in sorted(by_date.items())][:7]}
    others = _visible(user).exclude(pk=pk or 0).order_by("-created_at").values("pk", "title")[:50]
    return render(request, "forecasts/form.html", {
        "fc": fc, "req": req, "initial": initial, "conditions": conditions, "templates": ForecastTemplate.objects.all(),
        "others": list(others), "title": fc.title if fc else (f"Weather forecast for {req.places.first().place}" if req and req.places.exists() else "")})


@login_required
def forecast_copy_source(request, pk):
    """JSON for 'Enable Copy Data': days of a previously saved forecast."""
    fc = get_object_or_404(_visible(request.user), pk=pk)
    return JsonResponse(fc.data)


@login_required
def forecast_view(request, pk):
    fc = get_object_or_404(_visible(request.user), pk=pk)
    return render(request, "forecasts/view.html", {"fc": fc, "days": _with_icons(fc)})


def _pdf_bytes(request, fc):
    html = render_to_string("forecasts/print.html", {"fc": fc, "days": _with_icons(fc)}, request)
    from weasyprint import HTML
    return HTML(string=html, base_url=request.build_absolute_uri("/")).write_pdf()


@login_required
def forecast_pdf(request, pk):
    fc = get_object_or_404(_visible(request.user), pk=pk)
    try:
        pdf = _pdf_bytes(request, fc)
    except ImportError:
        return HttpResponse("PDF engine not installed (pip install weasyprint).", status=501)
    r = HttpResponse(pdf, content_type="application/pdf")
    r["Content-Disposition"] = f'attachment; filename="{re.sub(r"[^A-Za-z0-9_-]+", "_", fc.title)}.pdf"'
    return r


@require_POST
@approver_required
def forecast_approve(request, pk):
    fc = get_object_or_404(scope_station(DemandForecast.objects.all(), request.user), pk=pk)
    fc.status, fc.approved_by, fc.approved_label, fc.approved_at = DemandForecast.APPROVED, request.user, request.user.approver_label, timezone.now()
    fc.save()
    if fc.request:
        fc.request.completed, fc.request.completed_at = True, timezone.now()
        fc.request.save()
    if fc.requester:
        notify([fc.requester], f"Your forecast '{fc.title}' is ready", reverse("forecast_view", args=[fc.pk]))
    messages.success(request, "Approved. The requester can now see it.")
    return redirect("forecast_view", pk=fc.pk)


@require_POST
@editor_required
def forecast_delete(request, pk):
    if not request.user.can_delete:
        raise PermissionDenied
    get_object_or_404(scope_station(DemandForecast.objects.all(), request.user), pk=pk).delete()
    return redirect("forecast_list")


@staff_required
def forecast_email(request, pk):
    fc = get_object_or_404(scope_station(DemandForecast.objects.filter(status=DemandForecast.APPROVED), request.user), pk=pk)
    u = request.user
    default_msg = (f"Dear Sir/Madam,\n\nPlease find attached the {fc.title}.\n\nThis forecast is issued by the Meteorological Forecasting "
                   f"Division on request. Please contact us if you need any clarification.\n\nRegards,\n{u.display_name}\n"
                   f"{u.designation or u.role_label}\nMeteorological Forecasting Division\nGauchar, Tribhuvan International Airport, Kathmandu\n"
                   f"Tel: 01-4113345, 01-4113191 | aviationmet.mfd@gmail.com")
    if request.method == "POST":
        addrs = [a for a in re.split(r"[,;\s]+", request.POST.get("recipients", "")) if a]
        try:
            for a in addrs:
                validate_email(a)
        except ValidationError:
            addrs = []
        subject, message = request.POST.get("subject", "").strip(), request.POST.get("message", "").strip()
        if not (addrs and subject and message):
            messages.error(request, "Enter valid recipient addresses, a subject and a message.")
        else:
            as_to = request.POST.get("send_as") == "to"
            log = ForecastEmail(forecast=fc, sent_by=u, recipients=", ".join(addrs), send_as="to" if as_to else "bcc", subject=subject, message=message)
            try:
                pdf = _pdf_bytes(request, fc)
                m = EmailMessage(subject, message, to=addrs if as_to else [], bcc=[] if as_to else addrs)
                m.attach(f"{fc.title}.pdf", pdf, "application/pdf")
                m.send()
                log.ok = True
                log.pdf.save(f"{fc.pk}-{timezone.now():%Y%m%d%H%M%S}.pdf", ContentFile(pdf), save=False)
                messages.success(request, "Email sent.")
            except Exception as e:  # keep a record of failures too
                messages.error(request, f"Email failed: {e}")
            log.save()
            return redirect("forecast_email", pk=fc.pk)
    counts = {}
    for e in fc.emails.filter(ok=True):
        for a in e.recipients.split(", "):
            c = counts.setdefault(a, {"n": 0, "last": e.sent_at})
            c["n"] += 1
            c["last"] = max(c["last"], e.sent_at)
    return render(request, "forecasts/email.html", {"fc": fc, "default_msg": default_msg, "counts": counts, "history": fc.emails.all()})
