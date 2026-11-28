from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.listing import listing
from apps.accounts.models import User, notify
from apps.accounts.permissions import approver_required, editor_required, scope_station, staff_required

from .forms import RequestForm, TakeoffForm
from .models import AirlineRequest, RequestPlace, TakeoffData


@login_required
def request_new(request):
    u = request.user
    if not u.is_customer:
        return redirect("request_list")
    allowed = ["demand"] if u.role.forecast_only else [k for k, _ in AirlineRequest.KINDS]
    form = RequestForm(request.POST or None, allowed=allowed)
    dates, places = request.POST.getlist("p_date"), request.POST.getlist("p_place")
    pairs = [(d, p.strip()) for d, p in zip(dates, places) if d and p.strip()]
    if request.method == "POST" and form.is_valid():
        if form.cleaned_data["kind"] == AirlineRequest.DEMAND and not pairs:
            form.add_error(None, "Add at least one date and place.")
        else:
            r = form.save(commit=False)
            r.requester, r.station = u, u.station
            r.save()
            RequestPlace.objects.bulk_create([RequestPlace(request=r, date=d, place=p) for d, p in pairs])
            staff = User.objects.filter(is_active=True, role__is_customer=False, station__in=[u.station, *u.station.__class__.objects.filter(sees_all=True)])
            notify(staff, f"New {r.get_kind_display()} request from {u.display_name}", reverse("request_list"))
            messages.success(request, "Request sent.")
            return redirect("request_new")
    mine = AirlineRequest.objects.filter(requester=u).prefetch_related("places")[:30]
    return render(request, "airlines/request_new.html", {"form": form, "mine": mine, "pairs": pairs, "req_map": AirlineRequest.REQUIRED})


@staff_required
def request_list(request):
    qs = scope_station(AirlineRequest.objects.select_related("requester").prefetch_related("places"), request.user)
    cols = [("#", lambda o: o.pk), ("Type", lambda o: o.get_kind_display()), ("Requester", lambda o: o.requester.display_name),
            ("Flight", lambda o: o.flight_no), ("Destination", lambda o: o.destination),
            ("Status", lambda o: "Completed" if o.completed else "Pending"),
            ("Created", lambda o: timezone.localtime(o.created_at).strftime("%Y-%m-%d %H:%M"))]
    ctx, resp = listing(request, qs, "created_at", cols, "airline-requests")
    if resp:
        return resp
    ctx["items"] = sorted(ctx["page"].object_list, key=lambda r: r.completed)  # pending first
    return render(request, "airlines/request_list.html", ctx)


@staff_required
def pending_json(request):
    """Polled every 10 seconds by the bell in the top bar."""
    qs = scope_station(AirlineRequest.objects.filter(completed=False), request.user)
    return JsonResponse({"count": qs.count(), "latest": qs.order_by("-pk").values_list("pk", flat=True).first() or 0})


@require_POST
@editor_required
def request_toggle(request, pk):
    r = get_object_or_404(scope_station(AirlineRequest.objects.all(), request.user), pk=pk)
    r.completed = not r.completed
    r.completed_at = timezone.now() if r.completed else None
    r.save()
    return redirect("request_list")


@require_POST
@editor_required
def request_delete(request, pk):
    if not request.user.can_delete:
        raise PermissionDenied
    get_object_or_404(scope_station(AirlineRequest.objects.all(), request.user), pk=pk).delete()
    return redirect("request_list")


@editor_required
def takeoff_form(request, pk=None):
    """Take Off Form. ?request=ID opens it pre-filled from that airline request (and linked to it)."""
    inst = get_object_or_404(scope_station(TakeoffData.objects.all(), request.user), pk=pk) if pk else None
    req = None
    initial = {}
    if not inst and request.GET.get("request"):
        req = get_object_or_404(scope_station(AirlineRequest.objects.all(), request.user), pk=request.GET["request"], kind=AirlineRequest.TAKEOFF)
        initial["time"] = timezone.localtime(req.takeoff_time).strftime("%Y-%m-%dT%H:%M") if req.takeoff_time else None
    form = TakeoffForm(request.POST or None, instance=inst, initial=initial)
    if request.method == "POST" and form.is_valid():
        t = form.save(commit=False)
        if not inst:
            t.station, t.created_by = request.user.station, request.user
            t.request = get_object_or_404(AirlineRequest, pk=request.POST["request_id"]) if request.POST.get("request_id") else None
        t.save()
        messages.success(request, "Take off data saved.")
        return redirect("takeoff_form")
    qs = scope_station(TakeoffData.objects.select_related("created_by"), request.user)
    cols = [("Time", lambda o: timezone.localtime(o.time).strftime("%Y-%m-%d %H:%M")), ("QNH", lambda o: o.qnh), ("Wind", lambda o: o.wind),
            ("Temp", lambda o: o.temperature), ("Rain", lambda o: o.rain), ("Status", lambda o: o.status), ("Approved by", lambda o: o.approved_label)]
    ctx, resp = listing(request, qs, "created_at", cols, "takeoff-data")
    if resp:
        return resp
    ctx.update(form=form, editing=inst, req=req or (inst.request if inst else None))
    return render(request, "airlines/takeoff_form.html", ctx)


@require_POST
@approver_required
def takeoff_approve(request):
    ids = request.POST.getlist("ids")
    n = 0
    for t in scope_station(TakeoffData.objects.filter(pk__in=ids, status=TakeoffData.PENDING), request.user):
        t.status, t.approved_by, t.approved_label, t.approved_at = TakeoffData.APPROVED, request.user, request.user.approver_label, timezone.now()
        t.save()
        if t.request:
            t.request.completed, t.request.completed_at = True, timezone.now()
            t.request.save()
            notify([t.request.requester], "Your take off data is ready", reverse("takeoff_public"))
        n += 1
    messages.success(request, f"{n} entr{'y' if n == 1 else 'ies'} approved.")
    return redirect("takeoff_form")


@require_POST
@editor_required
def takeoff_delete(request, pk):
    if not request.user.can_delete:
        raise PermissionDenied
    get_object_or_404(scope_station(TakeoffData.objects.all(), request.user), pk=pk).delete()
    return redirect("takeoff_form")


@login_required
def takeoff_public(request):
    """Approved entries of the last 3 days; if none, the latest 220. From/To reaches further back."""
    base = scope_station(TakeoffData.objects.filter(status=TakeoffData.APPROVED), request.user)
    since = timezone.now() - timedelta(days=3)
    recent = base.filter(time__gte=since)
    if request.GET.get("f") != "1" and not recent.exists():
        base = base.filter(pk__in=base.order_by("-time").values_list("pk", flat=True)[:220])
    elif request.GET.get("f") != "1":
        base = recent
    cols = [("Time", lambda o: timezone.localtime(o.time).strftime("%Y-%m-%d %H:%M")), ("QNH", lambda o: o.qnh), ("Wind", lambda o: o.wind),
            ("Temp", lambda o: o.temperature), ("Rain", lambda o: o.rain)]
    ctx, resp = listing(request, base, "time", cols, "takeoff-approved")
    return resp or render(request, "airlines/takeoff_public.html", ctx)
