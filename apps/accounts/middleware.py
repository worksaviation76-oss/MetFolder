from django.shortcuts import redirect

ALLOWED = ("/profile", "/logout", "/static", "/media", "/password", "/admin/jsi18n")


class ForcePasswordChangeMiddleware:
    """First sign-in or admin reset: go to Profile and set your own password."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        u = request.user
        if u.is_authenticated and u.must_change_password and not request.path.startswith(ALLOWED):
            return redirect("profile")
        return self.get_response(request)
