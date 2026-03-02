"""
Dashboard Views - Main page views and camera streaming.

Uses a snapshot-polling approach instead of MJPEG StreamingHttpResponse
because Daphne/ASGI doesn't keep StreamingHttpResponse open long-lived.
The frontend polls /camera/snapshot/ every ~100ms to simulate a live feed.
"""
import cv2
import time
import threading
import logging
import numpy as np
from django.shortcuts import render, redirect, get_object_or_404
from django.http import StreamingHttpResponse, HttpResponse, JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.db.models import Count
from django.db.models.functions import TruncDate
from datetime import timedelta

from .models import Camera, Incident, DetectionMetrics
from crime_core.camera import get_camera, release_camera
from crime_core.detector import get_detector
from crime_core.tracker import ObjectTracker
from crime_core.activity import ActivityAnalyzer
from crime_core.recorder import get_recorder
from crime_core.alerts import get_alert_manager

logger = logging.getLogger(__name__)

# ── Global processing state ──────────────────────────────────────────
_processing = False
_processing_lock = threading.Lock()
_tracker = ObjectTracker()
_analyzer = ActivityAnalyzer()

# The latest annotated frame (JPEG bytes) ready for the snapshot endpoint
_latest_jpeg = None
_latest_jpeg_lock = threading.Lock()
_detection_thread = None
_detection_running = False


@login_required
def dashboard(request):
    """Main dashboard view."""
    cameras = Camera.objects.all()
    recent_incidents = Incident.objects.all()[:10]
    total_incidents = Incident.objects.count()
    today_incidents = Incident.objects.filter(
        timestamp__date=timezone.now().date()
    ).count()
    critical_count = Incident.objects.filter(severity='critical').count()

    # Weekly stats
    week_ago = timezone.now() - timedelta(days=7)
    weekly_incidents = Incident.objects.filter(timestamp__gte=week_ago).count()

    context = {
        'cameras': cameras,
        'recent_incidents': recent_incidents,
        'total_incidents': total_incidents,
        'today_incidents': today_incidents,
        'critical_count': critical_count,
        'weekly_incidents': weekly_incidents,
    }
    return render(request, 'dashboard/index.html', context)


@login_required
def incidents_view(request):
    """Incident history view with filtering."""
    incidents = Incident.objects.all()

    # Filters
    incident_type = request.GET.get('type', '')
    severity = request.GET.get('severity', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    search = request.GET.get('search', '')

    if incident_type:
        incidents = incidents.filter(incident_type=incident_type)
    if severity:
        incidents = incidents.filter(severity=severity)
    if date_from:
        incidents = incidents.filter(timestamp__date__gte=date_from)
    if date_to:
        incidents = incidents.filter(timestamp__date__lte=date_to)
    if search:
        incidents = incidents.filter(description__icontains=search)

    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(incidents, 15)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'incident_types': Incident.INCIDENT_TYPES,
        'filters': {
            'type': incident_type,
            'severity': severity,
            'date_from': date_from,
            'date_to': date_to,
            'search': search,
        }
    }
    return render(request, 'dashboard/incidents.html', context)


@login_required
def analytics_view(request):
    """Analytics and charts view."""
    # Daily incident counts (last 30 days)
    thirty_days_ago = timezone.now() - timedelta(days=30)
    daily_counts = (
        Incident.objects.filter(timestamp__gte=thirty_days_ago)
        .annotate(date=TruncDate('timestamp'))
        .values('date')
        .annotate(count=Count('id'))
        .order_by('date')
    )

    # Crime type distribution
    type_distribution = (
        Incident.objects.values('incident_type')
        .annotate(count=Count('id'))
        .order_by('-count')
    )

    # Severity distribution
    severity_distribution = (
        Incident.objects.values('severity')
        .annotate(count=Count('id'))
        .order_by('-count')
    )

    context = {
        'daily_counts': list(daily_counts),
        'type_distribution': list(type_distribution),
        'severity_distribution': list(severity_distribution),
    }
    return render(request, 'dashboard/analytics.html', context)


def _detection_loop():
    """
    Background thread: grabs frames from the camera, runs YOLOv8
    detection, draws annotations, and stores the latest JPEG in _latest_jpeg.
    """
    global _processing, _latest_jpeg, _detection_running

    detector = None
    detector_ready = False
    recorder = get_recorder()
    alert_manager = get_alert_manager()
    frame_count = 0

    # Load YOLOv8 model (may take a few seconds on first run)
    try:
        detector = get_detector()
        detector_ready = True
        logger.info("YOLOv8 detector loaded in detection thread")
    except Exception as e:
        logger.error(f"Failed to load detector: {e}")

    while _detection_running:
        camera = get_camera()
        if not camera.is_active:
            time.sleep(0.2)
            continue

        frame = camera.get_frame()
        if frame is None:
            # "Waiting" placeholder
            blank = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(blank, "Waiting for camera...", (120, 240),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 2)
            _, buf = cv2.imencode('.jpg', blank)
            with _latest_jpeg_lock:
                _latest_jpeg = buf.tobytes()
            time.sleep(0.05)
            continue

        frame_count += 1
        annotated = frame.copy()

        # ── Run detection every 2nd frame ────────────────────────────
        if _processing and detector_ready and detector and frame_count % 2 == 0:
            try:
                detections = detector.detect(frame)

                if detections:
                    tracked = _tracker.update(detections)
                    alerts = _analyzer.analyze(tracked, detections)
                    annotated = detector.draw_detections(frame, detections)
                    recorder.buffer_frame(annotated)

                    for alert_data in alerts:
                        alert = alert_manager.create_alert(alert_data)
                        if alert:
                            image_path = recorder.save_snapshot(annotated, alert_data['type'])
                            try:
                                camera_obj = Camera.objects.filter(status='online').first()
                                Incident.objects.create(
                                    incident_type=alert_data['type'],
                                    severity=alert_data['severity'],
                                    confidence_score=alert_data['confidence'],
                                    description=alert_data['description'],
                                    image=image_path if image_path else '',
                                    camera=camera_obj,
                                )
                            except Exception as e:
                                logger.error(f"Failed to save incident: {e}")

                # FPS + status overlay
                fps_text = f"FPS: {camera.fps:.1f} | Latency: {detector.detection_latency:.0f}ms"
                cv2.putText(annotated, fps_text, (10, 25),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                cv2.putText(annotated, "AI DETECTION: ACTIVE", (10, 50),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            except Exception as e:
                logger.error(f"Detection error: {e}")
        else:
            fps_text = f"FPS: {camera.fps:.1f}"
            cv2.putText(annotated, fps_text, (10, 25),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            if not _processing:
                cv2.putText(annotated, "AI DETECTION: PAUSED", (10, 50),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
            elif not detector_ready:
                cv2.putText(annotated, "LOADING AI MODEL...", (10, 50),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 255), 2)

        # ── Encode to JPEG and store ─────────────────────────────────
        try:
            _, buf = cv2.imencode('.jpg', annotated, [cv2.IMWRITE_JPEG_QUALITY, 75])
            with _latest_jpeg_lock:
                _latest_jpeg = buf.tobytes()
        except Exception as e:
            logger.error(f"Frame encode error: {e}")

        time.sleep(0.03)  # ~30 FPS cap


def _start_detection_thread():
    """Start the background detection thread if not already running."""
    global _detection_thread, _detection_running
    if _detection_thread and _detection_thread.is_alive():
        return
    _detection_running = True
    _detection_thread = threading.Thread(target=_detection_loop, daemon=True)
    _detection_thread.start()
    logger.info("Detection background thread started")


def _stop_detection_thread():
    """Stop the background detection thread."""
    global _detection_thread, _detection_running, _latest_jpeg
    _detection_running = False
    if _detection_thread:
        _detection_thread.join(timeout=5)
        _detection_thread = None
    with _latest_jpeg_lock:
        _latest_jpeg = None
    logger.info("Detection background thread stopped")


# ── Snapshot endpoint (replaces broken MJPEG streaming) ──────────────

def camera_snapshot(request):
    """
    Returns the latest annotated camera frame as a single JPEG image.
    The frontend polls this endpoint every ~100ms to simulate a live feed.
    No @login_required — manual auth check to avoid redirect for <img src="">.
    """
    if not request.user.is_authenticated:
        return HttpResponse(status=403)

    # Return latest frame if available
    with _latest_jpeg_lock:
        jpeg_bytes = _latest_jpeg

    if jpeg_bytes:
        resp = HttpResponse(jpeg_bytes, content_type='image/jpeg')
        resp['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        resp['Pragma'] = 'no-cache'
        return resp

    # No frame yet → return "Camera Offline" placeholder
    blank = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.putText(blank, "Camera Offline", (180, 240),
                cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 3)
    cv2.putText(blank, "Click Start to begin", (150, 290),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (150, 150, 150), 2)
    _, buf = cv2.imencode('.jpg', blank)
    resp = HttpResponse(buf.tobytes(), content_type='image/jpeg')
    resp['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    return resp


# Keep the old name as an alias so existing URL routes still work
video_feed = camera_snapshot


@login_required
@require_POST
def start_camera(request):
    """Start the USB camera and background detection thread."""
    global _processing
    device_index = int(request.POST.get('device_index', 0))
    camera = get_camera(device_index)

    if camera.start():
        _processing = True
        _start_detection_thread()

        # Update DB
        cam_obj, created = Camera.objects.get_or_create(
            device_index=device_index,
            defaults={'name': f'USB Camera {device_index}'}
        )
        cam_obj.set_online()
        logger.info(f"Camera {device_index} started via dashboard")
        return JsonResponse({'status': 'ok', 'message': 'Camera started'})

    logger.error(f"Failed to start camera {device_index}")
    return JsonResponse({
        'status': 'error',
        'message': 'Failed to open camera. Check USB connection.'
    }, status=500)


@login_required
@require_POST
def stop_camera(request):
    """Stop the USB camera and detection thread."""
    global _processing
    _processing = False
    _stop_detection_thread()
    release_camera()
    _tracker.reset()

    Camera.objects.filter(status='online').update(status='offline')
    logger.info("Camera stopped via dashboard")
    return JsonResponse({'status': 'ok', 'message': 'Camera stopped'})


@login_required
@require_POST
def toggle_detection(request):
    """Toggle AI detection on/off."""
    global _processing
    _processing = not _processing
    logger.info(f"Detection toggled: {'ON' if _processing else 'OFF'}")
    return JsonResponse({'status': 'ok', 'detection_active': _processing})
