from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import notify

from .models import Folder, FolderEvent, FolderVersion


def record(folder, action, user, note=""):
    FolderEvent.objects.create(folder=folder, action=action, by=user, by_name=user.display_name, note=note[:255])


def approve(folder, user):
    """Returns an error string, or None on success. Same checks for single and bulk approval."""
    if folder.status not in (Folder.NEW, Folder.EDITED):
        return "already approved or reverted"
    if not user.can_approve:
        return "you may not approve"
    if not user.sees_all_stations and folder.station_id != user.station_id:
        return "belongs to another station"
    if folder.kind == Folder.INTL and not (folder.flight_no and folder.destination and folder.departure_time):
        return "flight number, destination and departure time are required"
    with transaction.atomic():
        folder.status = Folder.APPROVED
        folder.approved_by, folder.approved_label, folder.approved_at = user, user.approver_label, timezone.now()
        folder.revert_reason = folder.revert_comment = ""
        folder.save()
        n = (folder.versions.order_by("-number").values_list("number", flat=True).first() or 0) + 1
        FolderVersion.objects.create(folder=folder, number=n, data=folder.snapshot(), approved_label=user.approver_label, by=user)
        record(folder, "approved", user)
    if folder.created_by and folder.created_by != user:
        notify([folder.created_by], f"{folder.title} was approved by {user.display_name}", reverse("folder_review", args=[folder.pk]))
    return None


def revert(folder, user, reason, comment=""):
    if not reason.strip():
        return "a reason is required"
    if folder.status not in (Folder.NEW, Folder.EDITED) or not user.can_approve:
        return "cannot revert this folder"
    folder.status, folder.revert_reason, folder.revert_comment = Folder.REVERTED, reason.strip(), comment.strip()
    folder.save()
    record(folder, "reverted", user, reason)
    if folder.created_by and folder.created_by != user:
        notify([folder.created_by], f"{folder.title} was sent back: {reason.strip()}", reverse("folder_edit", args=[folder.pk]))
    return None
