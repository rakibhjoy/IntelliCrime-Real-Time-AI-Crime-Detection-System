"""
API Views - REST endpoints for frontend JavaScript.
"""
import json
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_GET
from django.utils import timezone
from django.db.models import Count, Avg
from django.db.models.functions import TruncDate, TruncHour
from datetime import timedelta

from .models import Incident, Camera, DetectionMetrics
from crime_core.alerts import get_alert_manager
from crime_core.camera import get_camera, CameraManager


@login_required
@require_GET
def api_latest_incidents(request):
    """Get latest incidents for real-time updates."""
    limit = int(request.GET.get('limit', 10))
    since = request.GET.get('since', '')

    incidents = Incident.objects.all()
    if since:
        incidents = incidents.filter(timestamp__gt=since)

    incidents = incidents[:limit]

    data = [{
        'id': inc.id,
        'type': inc.incident_type,
        'type_display': inc.get_incident_type_display(),
        'severity': inc.severity,
        'confidence': inc.confidence_percent,
        'description': inc.description,
        'image': inc.image.url if inc.image else None,
        'timestamp': inc.timestamp.isoformat(),
        'camera': inc.camera.name if inc.camera else 'Unknown',
    } for inc in incidents]

    return JsonResponse({'incidents': data, 'count': len(data)})


@login_required
@require_GET
def api_active_alerts(request):
    """Get active unacknowledged alerts."""
    alert_manager = get_alert_manager()
    alerts = alert_manager.get_active_alerts()
    return JsonResponse({'alerts': alerts, 'count': len(alerts)})


@login_required
def api_acknowledge_alert(request, alert_id):
    """Acknowledge an alert."""
    alert_manager = get_alert_manager()
    success = alert_manager.acknowledge_alert(alert_id)
    return JsonResponse({'status': 'ok' if success else 'not_found'})


@login_required
@require_GET
def api_camera_status(request):
    """Get camera status."""
    camera = get_camera()
    cameras_db = list(Camera.objects.values('id', 'name', 'device_index', 'status', 'last_active'))

    return JsonResponse({
        'active': camera.is_active,
        'fps': round(camera.fps, 1),
        'cameras': cameras_db,
    })


@login_required
@require_GET
def api_dashboard_stats(request):
    """Get dashboard statistics."""
    now = timezone.now()
    today = now.date()
    week_ago = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)

    # Counts
    total = Incident.objects.count()
    today_count = Incident.objects.filter(timestamp__date=today).count()
    week_count = Incident.objects.filter(timestamp__gte=week_ago).count()
    critical = Incident.objects.filter(severity='critical', is_acknowledged=False).count()

    # Daily trend (last 7 days)
    daily_trend = list(
        Incident.objects.filter(timestamp__gte=week_ago)
        .annotate(date=TruncDate('timestamp'))
        .values('date')
        .annotate(count=Count('id'))
        .order_by('date')
    )

    # Type distribution
    type_dist = list(
        Incident.objects.values('incident_type')
        .annotate(count=Count('id'))
        .order_by('-count')[:8]
    )

    # Severity distribution
    severity_dist = list(
        Incident.objects.values('severity')
        .annotate(count=Count('id'))
    )

    # Hourly activity today
    hourly = list(
        Incident.objects.filter(timestamp__date=today)
        .annotate(hour=TruncHour('timestamp'))
        .values('hour')
        .annotate(count=Count('id'))
        .order_by('hour')
    )

    return JsonResponse({
        'total_incidents': total,
        'today_incidents': today_count,
        'weekly_incidents': week_count,
        'critical_alerts': critical,
        'daily_trend': [{'date': str(d['date']), 'count': d['count']} for d in daily_trend],
        'type_distribution': [{'type': d['incident_type'], 'count': d['count']} for d in type_dist],
        'severity_distribution': [{'severity': d['severity'], 'count': d['count']} for d in severity_dist],
        'hourly_activity': [{'hour': d['hour'].isoformat(), 'count': d['count']} for d in hourly],
    })


@login_required
@require_GET
def api_detection_metrics(request):
    """Get detection performance metrics."""
    metrics = DetectionMetrics.objects.first()
    if metrics:
        return JsonResponse({
            'fps': metrics.fps,
            'latency_ms': metrics.detection_latency_ms,
            'precision': metrics.precision,
            'recall': metrics.recall,
            'f1_score': metrics.f1_score,
            'model': metrics.model_version,
        })
    return JsonResponse({
        'fps': 0, 'latency_ms': 0, 'precision': 0,
        'recall': 0, 'f1_score': 0, 'model': 'yolov8n'
    })


@login_required
@require_GET
def api_available_cameras(request):
    """List available USB cameras."""
    available = CameraManager.list_cameras()
    return JsonResponse({'cameras': available})
