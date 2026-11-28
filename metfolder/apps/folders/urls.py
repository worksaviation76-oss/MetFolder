from django.urls import path
from . import views as v

urlpatterns = [
    path("sectors/", v.sectors, name="sectors"),
    path("intl/bulk/", v.bulk_create, name="bulk_create"),
    path("bulk-approve/", v.bulk_approve, name="bulk_approve"),
    path("api/route/<int:pk>/", v.api_route, name="api_route"),
    path("api/weather/", v.api_weather, name="api_weather"),
    path("<int:pk>/edit/", v.folder_edit, name="folder_edit"),
    path("<int:pk>/review/", v.folder_review, name="folder_review"),
    path("<int:pk>/pdf/", v.folder_pdf, name="folder_pdf"),
    path("<int:pk>/approve/", v.folder_approve, name="folder_approve"),
    path("<int:pk>/revert/", v.folder_revert, name="folder_revert"),
    path("<int:pk>/duplicate/", v.folder_duplicate, name="folder_duplicate"),
    path("<int:pk>/delete/", v.folder_delete, name="folder_delete"),
    path("<int:pk>/history/", v.folder_history, name="folder_history"),
    path("<str:kind>/", v.folder_list, name="folder_list"),
    path("<str:kind>/new/", v.folder_edit, name="folder_new"),
]
