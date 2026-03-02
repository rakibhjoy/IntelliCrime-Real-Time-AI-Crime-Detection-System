"""
Activity Analysis Module.
Implements crime detection logic: loitering, theft, running, after-hours.

Thresholds are tuned to **minimize false positives**.  A normal person
walking in frame should never trigger an alert.  Only genuinely
suspicious behaviour should be flagged.
"""
import time
import math
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class ActivityAnalyzer:
    """Analyzes tracked objects for suspicious activity patterns."""

    def __init__(self, loitering_threshold=60, running_speed_threshold=350,
                 restricted_hours_start=22, restricted_hours_end=6):
        # ── Thresholds (tuned to suppress false alarms) ───────────
        self.loitering_threshold = loitering_threshold        # 60 s – 1 full minute
        self.running_speed_threshold = running_speed_threshold  # 350 px/s – true sprint only
        self.restricted_hours_start = restricted_hours_start    # 10 PM
        self.restricted_hours_end = restricted_hours_end        # 6 AM
        self.object_history = {}

        # Cooldown per alert type per object so the same person doesn't
        # generate hundreds of alerts.  {(obj_id, alert_type): last_time}
        self._alert_cooldowns = {}
        self._cooldown_period = 30  # seconds between repeated alerts

    def _is_on_cooldown(self, obj_id, alert_type):
        """Return True if this (obj, alert) pair fired recently."""
        key = (obj_id, alert_type)
        last = self._alert_cooldowns.get(key, 0)
        if time.time() - last < self._cooldown_period:
            return True
        self._alert_cooldowns[key] = time.time()
        return False

    def analyze(self, tracked_objects, detections):
        """
        Analyze all tracked objects and detections for suspicious activity.
        Returns: list of alerts [{'type', 'severity', 'confidence', 'description', 'bbox'}]
        """
        alerts = []

        # 1. Check for weapon detection (always check – highest priority)
        weapon_alerts = self._check_weapons(detections)
        alerts.extend(weapon_alerts)

        # 2. Check for loitering (60 s stationary)
        loitering_alerts = self._check_loitering(tracked_objects)
        alerts.extend(loitering_alerts)

        # 3. Check for running (true sprinting only)
        running_alerts = self._check_running(tracked_objects)
        alerts.extend(running_alerts)

        # 4. Check for theft patterns (stricter logic)
        theft_alerts = self._check_theft(tracked_objects)
        alerts.extend(theft_alerts)

        # 5. Check after-hours activity
        after_hours_alerts = self._check_after_hours(tracked_objects)
        alerts.extend(after_hours_alerts)

        return alerts

    def _check_weapons(self, detections):
        """Check for weapon detections — require high confidence."""
        alerts = []
        weapon_keywords = {'knife', 'scissors', 'gun', 'pistol', 'rifle'}

        for det in detections:
            class_lower = det['class'].lower()
            if class_lower not in weapon_keywords:
                continue
            # Require higher confidence for weapon alerts (reduce false positives)
            if det['confidence'] < 0.65:
                continue

            if class_lower in ('gun', 'pistol', 'rifle'):
                weapon_type = 'gun_detected'
            elif class_lower == 'knife':
                weapon_type = 'knife_detected'
            else:
                weapon_type = 'weapon_detected'
            alerts.append({
                'type': weapon_type,
                'severity': 'critical',
                'confidence': det['confidence'],
                'description': f"🔴 WEAPON DETECTED: {det['class']} with {det['confidence']:.0%} confidence!",
                'bbox': det['bbox'],
            })
        return alerts

    def _check_loitering(self, tracked_objects):
        """Detect loitering — person stationary in one area for a long time."""
        alerts = []
        for obj_id, obj in tracked_objects.items():
            if obj.class_name != 'person':
                continue

            duration = obj.duration
            if duration < self.loitering_threshold:
                continue

            # Must be genuinely stationary (very little total movement)
            if obj.total_distance > 150:
                continue  # They're walking around, not loitering

            if self._is_on_cooldown(obj_id, 'loitering'):
                continue

            alerts.append({
                'type': 'loitering',
                'severity': 'medium',
                'confidence': min(0.5 + (duration / 180), 0.95),
                'description': f"🟠 LOITERING: Person stationary for {int(duration)}s",
                'bbox': obj.bbox,
            })
        return alerts

    def _check_running(self, tracked_objects):
        """Detect running — only true sprinting, not normal walking."""
        alerts = []
        for obj_id, obj in tracked_objects.items():
            if obj.class_name != 'person':
                continue

            # Use smoothed speed (average over last 5 positions) to avoid
            # single-frame noise triggering a running alert.
            avg_speed = obj.average_speed if hasattr(obj, 'average_speed') else obj.speed
            if avg_speed <= self.running_speed_threshold:
                continue

            # Must have been tracked for at least 1 second
            if obj.duration < 1.0:
                continue

            if self._is_on_cooldown(obj_id, 'running'):
                continue

            alerts.append({
                'type': 'running',
                'severity': 'medium',
                'confidence': min(0.6 + (avg_speed / 800), 0.95),
                'description': f"🟠 RUNNING DETECTED: Person sprinting ({int(avg_speed)} px/s)",
                'bbox': obj.bbox,
            })
        return alerts

    def _check_theft(self, tracked_objects):
        """
        Detect potential theft patterns (strict rules):
        - A non-person object must disappear for at least 20 frames (~0.7s)
        - A person must be within 80 px of where the object was
        - The object must NOT be a large item (vehicle, chair, etc.)
        - Cooldown per pair to avoid spam
        """
        alerts = []
        persons = {k: v for k, v in tracked_objects.items() if v.class_name == 'person'}
        objects = {k: v for k, v in tracked_objects.items() if v.class_name != 'person'}

        # Items too big / unlikely to be stolen
        non_stealable = {'car', 'motorcycle', 'bus', 'truck', 'bicycle',
                         'chair', 'bench', 'bed', 'dining table', 'toilet',
                         'tv', 'couch', 'potted plant', 'person'}

        for obj_id, obj in objects.items():
            if obj.class_name.lower() in non_stealable:
                continue

            # Object must have truly disappeared for a while (≥20 frames)
            if obj.disappeared_frames < 20 or obj.disappeared_frames > 60:
                continue

            # Object must have been tracked for at least 2 seconds before disappearing
            if obj.duration < 2.0:
                continue

            for p_id, person in persons.items():
                dist = math.sqrt(
                    (person.center[0] - obj.center[0]) ** 2 +
                    (person.center[1] - obj.center[1]) ** 2
                )
                if dist > 80:  # tighter proximity
                    continue

                if self._is_on_cooldown(obj_id, 'theft_suspected'):
                    continue

                alerts.append({
                    'type': 'theft_suspected',
                    'severity': 'high',
                    'confidence': 0.60,
                    'description': f"🟡 THEFT SUSPECTED: {obj.class_name} disappeared near person",
                    'bbox': person.bbox,
                })
        return alerts

    def _check_after_hours(self, tracked_objects):
        """Detect activity during restricted hours (with cooldown)."""
        alerts = []
        current_hour = datetime.now().hour

        is_restricted = (current_hour >= self.restricted_hours_start or
                         current_hour < self.restricted_hours_end)

        if not is_restricted:
            return alerts

        persons = {k: v for k, v in tracked_objects.items() if v.class_name == 'person'}
        if not persons:
            return alerts

        # Use a global cooldown key so we don't spam after-hours alerts
        if self._is_on_cooldown(-1, 'after_hours'):
            return alerts

        alerts.append({
            'type': 'after_hours',
            'severity': 'high',
            'confidence': 0.8,
            'description': f"🟠 AFTER-HOURS: {len(persons)} person(s) detected during restricted hours",
            'bbox': list(persons.values())[0].bbox if persons else None,
        })
        return alerts
