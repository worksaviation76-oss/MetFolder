from django.urls import path
from . import views as v

urlpatterns = [
    path("", v.forecast_list, name="forecast_list"),
    path("new/", v.forecast_edit, name="forecast_new"),
    path("<int:pk>/", v.forecast_view, name="forecast_view"),
    path("<int:pk>/edit/", v.forecast_edit, name="forecast_edit"),
    path("<int:pk>/data.json", v.forecast_copy_source, name="forecast_copy_source"),
    path("<int:pk>/pdf/", v.forecast_pdf, name="forecast_pdf"),
    path("<int:pk>/approve/", v.forecast_approve, name="forecast_approve"),
    path("<int:pk>/delete/", v.forecast_delete, name="forecast_delete"),
    path("<int:pk>/email/", v.forecast_email, name="forecast_email"),
]
