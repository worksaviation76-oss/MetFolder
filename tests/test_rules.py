"""Django tests for the main rules: python manage.py test tests"""
from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import Role, Station, User
from apps.accounts.validators import ComplexPasswordValidator
from apps.folders import services
from apps.folders.models import Folder


class Rules(TestCase):
    def setUp(self):
        self.ktm = Station.objects.create(code="VNKT", name="Kathmandu", sees_all=True)
        self.pkr = Station.objects.create(code="VNPR", name="Pokhara")
        self.fc = Role.objects.create(name="Forecaster", can_edit=True, can_approve=True)
        self.admin = User.objects.create_user("ram", "r@x.np", "Aa1!aaaa", first_name="Ram", role=self.fc, is_approver=True, station=self.ktm)
        self.user = User.objects.create_user("sita", "s@x.np", "Aa1!aaaa", role=self.fc, is_approver=False, station=self.ktm)
        self.pk_admin = User.objects.create_user("maya", "m@x.np", "Aa1!aaaa", role=self.fc, is_approver=True, station=self.pkr)

    def folder(self, **kw):
        return Folder.objects.create(kind=Folder.DOM, station=self.ktm, issue_date=timezone.now(), created_by=self.user, **kw)

    def test_user_variant_cannot_approve(self):
        self.assertEqual(services.approve(self.folder(), self.user), "you may not approve")

    def test_approved_by_shows_real_name_and_role(self):
        f = self.folder()
        self.assertIsNone(services.approve(f, self.admin))
        f.refresh_from_db()
        self.assertEqual(f.approved_label, "Ram, Forecaster")

    def test_station_scope_blocks_other_station_approval(self):
        self.assertEqual(services.approve(self.folder(), self.pk_admin), "belongs to another station")

    def test_edit_after_approval_keeps_versions(self):
        f = self.folder(metar="A")
        services.approve(f, self.admin)
        f.metar, f.status = "B", Folder.EDITED
        f.save()
        services.approve(f, self.admin)
        v = list(f.versions.order_by("number"))
        self.assertEqual([x.number for x in v], [1, 2])
        self.assertIn("Metar changed", v[1].changes_from(v[0]))

    def test_revert_needs_reason(self):
        self.assertEqual(services.revert(self.folder(), self.admin, " "), "a reason is required")

    def test_password_rules(self):
        v = ComplexPasswordValidator()
        v.validate("Aa1!aaaa")
        for bad in ("Sh1!", "alllowercase1!", "NoSymbol123", "nonumber!Aa"):
            with self.assertRaises(Exception):
                v.validate(bad)
