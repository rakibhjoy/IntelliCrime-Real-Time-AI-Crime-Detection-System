"""API URL routes."""
from django.urls import path
from . import api_views

urlpatterns = [
    path('incidents/', api_views.api_latest_incidents, name='api_incidents'),
    path('alerts/', api_views.api_active_alerts, name='api_alerts'),
    path('alerts/<int:alert_id>/acknowledge/', api_views.api_acknowledge_alert, name='api_ack_alert'),
    path('camera/status/', api_views.api_camera_status, name='api_camera_status'),
    path('camera/available/', api_views.api_available_cameras, name='api_available_cameras'),
    path('stats/', api_views.api_dashboard_stats, name='api_stats'),
    path('metrics/', api_views.api_detection_metrics, name='api_metrics'),
]
