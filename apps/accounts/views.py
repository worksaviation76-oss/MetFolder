from django.contrib import messages
from django.contrib.auth import authenticate, login, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import User


@login_required
def dashboard(request):
    from apps.folders.models import Folder
    from apps.accounts.permissions import scope_station
    qs = scope_station(Folder.objects.filter(deleted=False), request.user)
    if request.user.is_customer:
        qs = qs.filter(status=Folder.APPROVED)
    cards = [("Domestic", "folder_list", {"kind": "dom"}, qs.filter(kind=Folder.DOM).count()),
             ("International", "folder_list", {"kind": "intl"}, qs.filter(kind=Folder.INTL).count())]
    return render(request, "accounts/dashboard.html", {"cards": cards})


@login_required
def profile(request):
    u = request.user
    if request.method == "POST":
        u.first_name = request.POST.get("first_name", "").strip()
        u.last_name = request.POST.get("last_name", "").strip()
        u.email = request.POST.get("email", u.email).strip()
        u.mobile = request.POST.get("mobile", "").strip()
        for f in ("photo", "signature"):
            if request.FILES.get(f):
                setattr(u, f, request.FILES[f])
        new, again = request.POST.get("new_password", ""), request.POST.get("confirm_password", "")
        pin = request.POST.get("pin", "").strip()
        if pin:
            if not (pin.isdigit() and 4 <= len(pin) <= 8):
                messages.error(request, "PIN must be 4 to 8 digits.")
                return redirect("profile")
            u.pin_hash = make_password(pin)
        if new or again:
            if new != again:
                messages.error(request, "Passwords do not match.")
                return redirect("profile")
            try:
                validate_password(new, u)
            except ValidationError as e:
                messages.error(request, " ".join(e.messages))
                return redirect("profile")
            u.set_password(new)
            u.must_change_password = False
        elif u.must_change_password:
            messages.error(request, "Choose your own password before using MetFolder.")
            return redirect("profile")
        u.save()
        update_session_auth_hash(request, u)
        messages.success(request, "Profile saved.")
        return redirect("profile")
    return render(request, "accounts/profile.html")


def pin_login(request):
    """PIN sign-in: username + PIN, limited to 5 tries per 15 minutes."""
    if request.method == "POST":
        name = request.POST.get("username", "").strip().lower()
        key = f"pin:{name}"
        if cache.get(key, 0) >= 5:
            messages.error(request, "Too many attempts. Try again in 15 minutes.")
            return redirect("pin_login")
        u = User.objects.filter(username__iexact=name, is_active=True).first()
        if u and u.pin_hash and check_password(request.POST.get("pin", ""), u.pin_hash):
            cache.delete(key)
            login(request, u, backend="apps.accounts.backends.EmailOrUsernameBackend")
            return redirect("dashboard")
        cache.set(key, cache.get(key, 0) + 1, 900)
        messages.error(request, "Wrong username or PIN.")
    return render(request, "registration/pin_login.html")


@login_required
def notifications(request):
    if request.method == "POST":
        request.user.notifications.filter(pk=request.POST.get("id")).update(is_read=True)
        return redirect("notifications")
    return render(request, "accounts/notifications.html", {"items": request.user.notifications.all()[:100]})


@login_required
def docs(request):
    return render(request, "accounts/docs.html")
