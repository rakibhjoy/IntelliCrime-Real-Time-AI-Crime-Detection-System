from django.contrib import admin
from .models import Camera, Incident, UserProfile, DetectionMetrics


@admin.register(Camera)
class CameraAdmin(admin.ModelAdmin):
    list_display = ('name', 'device_index', 'status', 'last_active')
    list_filter = ('status',)


@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    list_display = ('incident_type', 'severity', 'confidence_score', 'camera', 'timestamp', 'is_acknowledged')
    list_filter = ('incident_type', 'severity', 'is_acknowledged')
    search_fields = ('description',)
    date_hierarchy = 'timestamp'


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'phone', 'receive_alerts')
    list_filter = ('role',)


@admin.register(DetectionMetrics)
class DetectionMetricsAdmin(admin.ModelAdmin):
    list_display = ('timestamp', 'fps', 'detection_latency_ms', 'model_version')
