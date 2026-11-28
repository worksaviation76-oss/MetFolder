from django.urls import path
from . import views as v

urlpatterns = [
    path("new/", v.request_new, name="request_new"),
    path("", v.request_list, name="request_list"),
    path("pending.json", v.pending_json, name="pending_json"),
    path("<int:pk>/toggle/", v.request_toggle, name="request_toggle"),
    path("<int:pk>/delete/", v.request_delete, name="request_delete"),
    path("takeoff/", v.takeoff_form, name="takeoff_form"),
    path("takeoff/<int:pk>/edit/", v.takeoff_form, name="takeoff_edit"),
    path("takeoff/approve/", v.takeoff_approve, name="takeoff_approve"),
    path("takeoff/<int:pk>/delete/", v.takeoff_delete, name="takeoff_delete"),
    path("takeoff/data/", v.takeoff_public, name="takeoff_public"),
]
