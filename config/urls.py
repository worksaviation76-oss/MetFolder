from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("apps.accounts.urls")),
    path("folders/", include("apps.folders.urls")),
    path("requests/", include("apps.airlines.urls")),
    path("forecasts/", include("apps.forecasts.urls")),
    path("reports/", include("apps.reports.urls")),
    path("api/v1/", include("config.api")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
