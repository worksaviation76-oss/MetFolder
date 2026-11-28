from django.shortcuts import redirect
from django.utils import timezone

OPEN = ("/requests/new", "/logout", "/static", "/media", "/profile", "/api/")


class DailyRequestMiddleware:
    """Airline users must file one request each day before the dashboard and folders open."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        u = request.user
        if u.is_authenticated and u.is_customer and u.role.daily_request_required and not request.path.startswith(OPEN):
            from .models import AirlineRequest
            if not AirlineRequest.objects.filter(requester=u, created_at__date=timezone.localdate()).exists():
                return redirect("request_new")
        return self.get_response(request)
