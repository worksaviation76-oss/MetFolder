import secrets
import string

from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import PasswordResetForm

from .models import Designation, Notification, Role, Station, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "get_full_name", "email", "role", "is_approver", "station", "is_active")
    list_filter = ("role", "station", "is_approver", "is_active")
    fieldsets = BaseUserAdmin.fieldsets + (("MetFolder", {"fields": (
        "role", "is_approver", "station", "designation", "mobile", "photo", "signature", "must_change_password")}),)
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("username", "email", "password1", "password2")}),
        ("MetFolder", {"fields": ("first_name", "last_name", "role", "is_approver", "station", "designation", "mobile")}),
    )
    actions = ["send_reset_link", "random_password", "require_change", "deactivate", "activate"]

    @admin.action(description="Email a password-reset link (valid 5 minutes)")
    def send_reset_link(self, request, qs):
        for u in qs:
            f = PasswordResetForm({"email": u.email})
            if f.is_valid():
                f.save(request=request, email_template_name="registration/pw_email.txt")
        messages.success(request, "Reset links sent.")

    @admin.action(description="Set a random password (shown once; user must change it)")
    def random_password(self, request, qs):
        chars = string.ascii_letters + string.digits + "!@#$%&*"
        for u in qs:
            pw = "Aa1!" + "".join(secrets.choice(chars) for _ in range(10))
            u.set_password(pw)
            u.must_change_password = True
            u.save()
            messages.warning(request, f"{u.username}: {pw}")

    @admin.action(description="Require a new password at next sign-in")
    def require_change(self, request, qs):
        qs.update(must_change_password=True)

    @admin.action(description="Deactivate (cannot sign in; history stays)")
    def deactivate(self, request, qs):
        qs.update(is_active=False)

    @admin.action(description="Activate")
    def activate(self, request, qs):
        qs.update(is_active=True)


admin.site.register([Station, Designation, Role, Notification])
