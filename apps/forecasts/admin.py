from django.contrib import admin
from .models import DemandForecast, ForecastEmail, ForecastTemplate, WeatherCondition


class SuperOnly(admin.ModelAdmin):
    """Templates and the icon library are edited by the Super Administrator only."""
    def has_module_permission(self, request):
        return request.user.is_superuser

    has_add_permission = has_change_permission = has_delete_permission = has_view_permission = lambda self, request, obj=None: request.user.is_superuser


@admin.register(WeatherCondition)
class ConditionAdmin(SuperOnly):
    list_display = ("name", "icon")


@admin.register(ForecastTemplate)
class TemplateAdmin(SuperOnly):
    list_display = ("name", "default_days", "is_default")


admin.site.register([DemandForecast, ForecastEmail])
