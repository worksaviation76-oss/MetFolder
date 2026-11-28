from django.contrib.auth.models import AbstractUser
from django.db import models


class Station(models.Model):
    code = models.CharField(max_length=4, unique=True)  # ICAO, e.g. VNKT
    name = models.CharField(max_length=80)
    sees_all = models.BooleanField(default=False, help_text="Users of this station see every station's data")

    def __str__(self):
        return f"{self.name} ({self.code})"


class Designation(models.Model):
    name = models.CharField(max_length=80, unique=True)

    def __str__(self):
        return self.name


class Role(models.Model):
    """Editable by the Super Administrator (Django admin). Flags drive every permission check."""
    name = models.CharField(max_length=60, unique=True)
    is_customer = models.BooleanField(default=False, help_text="Airline-side role: reads approved output only")
    forecast_only = models.BooleanField(default=False, help_text="Customer who may only request demand forecasts")
    daily_request_required = models.BooleanField(default=False, help_text="Must file one request per day")
    can_edit = models.BooleanField(default=False, help_text="Create and edit folders / takeoff / forecasts")
    can_delete = models.BooleanField(default=False)
    can_approve = models.BooleanField(default=False, help_text="Applies to users marked 'Admin' (approver)")
    can_manage_users = models.BooleanField(default=False)

    def __str__(self):
        return self.name


class User(AbstractUser):
    email = models.EmailField(unique=True)
    role = models.ForeignKey(Role, null=True, blank=True, on_delete=models.PROTECT)
    is_approver = models.BooleanField(default=False, help_text="'Admin' variant: may approve and revert")
    station = models.ForeignKey(Station, null=True, blank=True, on_delete=models.PROTECT)
    designation = models.ForeignKey(Designation, null=True, blank=True, on_delete=models.SET_NULL)
    mobile = models.CharField(max_length=20, blank=True)
    photo = models.ImageField(upload_to="profiles/", blank=True)
    signature = models.ImageField(upload_to="signatures/", blank=True)
    must_change_password = models.BooleanField(default=False)
    pin_hash = models.CharField(max_length=128, blank=True)

    REQUIRED_FIELDS = ["email"]

    def _flag(self, name):
        return self.is_superuser or bool(self.role and getattr(self.role, name))

    @property
    def is_customer(self):
        return not self.is_superuser and bool(self.role and self.role.is_customer)

    @property
    def is_staff_role(self):
        return not self.is_customer

    @property
    def can_edit(self):
        return self._flag("can_edit")

    @property
    def can_delete(self):
        return self._flag("can_delete")

    @property
    def can_approve(self):
        return self.is_superuser or bool(self.role and self.role.can_approve and self.is_approver)

    @property
    def sees_all_stations(self):
        return self.is_superuser or bool(self.station and self.station.sees_all)

    @property
    def display_name(self):
        return self.get_full_name() or self.username

    @property
    def role_label(self):
        base = "Super Administrator" if self.is_superuser else (self.role.name if self.role else "No role")
        if self.is_superuser or self.is_customer or not self.role:
            return base
        return f"{base} ({'Admin' if self.is_approver else 'User'})"

    @property
    def approver_label(self):
        """Shown on printed folders: real name and real role of the approver."""
        return f"{self.display_name}, {'Super Administrator' if self.is_superuser else (self.role.name if self.role else '')}"

    @property
    def can_sign(self):
        return bool(self.get_full_name() and self.signature)


class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    text = models.CharField(max_length=255)
    url = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


def notify(users, text, url=""):
    Notification.objects.bulk_create([Notification(user=u, text=text, url=url) for u in set(users) if u])
