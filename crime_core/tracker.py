"""
Object Tracker Module.
Tracks detected objects across frames for theft detection and movement analysis.
"""
import time
import math
import logging

logger = logging.getLogger(__name__)


class TrackedObject:
    """Represents a tracked object across frames."""

    def __init__(self, obj_id, class_name, center, bbox, confidence):
        self.obj_id = obj_id
        self.class_name = class_name
        self.center = center
        self.bbox = bbox
        self.confidence = confidence
        self.positions = [center]
        self.timestamps = [time.time()]
        self.first_seen = time.time()
        self.last_seen = time.time()
        self.is_stationary = False
        self.disappeared_frames = 0
        self.max_disappeared = 30  # frames before considered gone

    def update(self, center, bbox, confidence):
        """Update tracked object with new position."""
        self.center = center
        self.bbox = bbox
        self.confidence = confidence
        self.positions.append(center)
        self.timestamps.append(time.time())
        self.last_seen = time.time()
        self.disappeared_frames = 0

        # Keep only last 100 positions
        if len(self.positions) > 100:
            self.positions = self.positions[-100:]
            self.timestamps = self.timestamps[-100:]

    @property
    def duration(self):
        """Time in seconds the object has been tracked."""
        return time.time() - self.first_seen

    @property
    def speed(self):
        """Estimated speed based on recent positions (pixels/sec)."""
        if len(self.positions) < 2:
            return 0
        p1 = self.positions[-2]
        p2 = self.positions[-1]
        dt = self.timestamps[-1] - self.timestamps[-2]
        if dt == 0:
            return 0
        dist = math.sqrt((p2[0] - p1[0]) ** 2 + (p2[1] - p1[1]) ** 2)
        return dist / dt

    @property
    def average_speed(self):
        """
        Smoothed speed averaged over the last 5 position samples.
        This avoids single-frame jitter from triggering a false "running" alert.
        """
        n = min(len(self.positions), 6)  # need at least 2 points
        if n < 2:
            return 0
        recent_pos = self.positions[-n:]
        recent_ts = self.timestamps[-n:]
        total_dist = 0
        for i in range(1, len(recent_pos)):
            dx = recent_pos[i][0] - recent_pos[i - 1][0]
            dy = recent_pos[i][1] - recent_pos[i - 1][1]
            total_dist += math.sqrt(dx * dx + dy * dy)
        total_time = recent_ts[-1] - recent_ts[0]
        if total_time <= 0:
            return 0
        return total_dist / total_time

    @property
    def total_distance(self):
        """Total distance traveled."""
        if len(self.positions) < 2:
            return 0
        total = 0
        for i in range(1, len(self.positions)):
            p1, p2 = self.positions[i - 1], self.positions[i]
            total += math.sqrt((p2[0] - p1[0]) ** 2 + (p2[1] - p1[1]) ** 2)
        return total


class ObjectTracker:
    """Simple centroid-based object tracker."""

    def __init__(self, max_distance=80, max_disappeared=30):
        self.tracked_objects = {}
        self.next_id = 0
        self.max_distance = max_distance
        self.max_disappeared = max_disappeared

    def update(self, detections):
        """
        Update tracker with new detections.
        Returns: dict of tracked objects
        """
        if not detections:
            # Mark all objects as potentially disappeared
            to_remove = []
            for obj_id, obj in self.tracked_objects.items():
                obj.disappeared_frames += 1
                if obj.disappeared_frames > self.max_disappeared:
                    to_remove.append(obj_id)
            for obj_id in to_remove:
                del self.tracked_objects[obj_id]
            return self.tracked_objects

        # Extract centers from detections
        new_centers = [(d['center'], d) for d in detections]

        if not self.tracked_objects:
            # Register all as new
            for center, det in new_centers:
                self._register(det)
        else:
            # Match existing objects to new detections
            used_ids = set()
            used_detections = set()

            # Find closest matches
            matches = []
            for obj_id, obj in self.tracked_objects.items():
                for i, (center, det) in enumerate(new_centers):
                    dist = math.sqrt(
                        (obj.center[0] - center[0]) ** 2 +
                        (obj.center[1] - center[1]) ** 2
                    )
                    if dist < self.max_distance and obj.class_name == det['class']:
                        matches.append((dist, obj_id, i))

            matches.sort(key=lambda x: x[0])

            for dist, obj_id, det_idx in matches:
                if obj_id in used_ids or det_idx in used_detections:
                    continue
                center, det = new_centers[det_idx]
                self.tracked_objects[obj_id].update(center, det['bbox'], det['confidence'])
                used_ids.add(obj_id)
                used_detections.add(det_idx)

            # Register unmatched detections
            for i, (center, det) in enumerate(new_centers):
                if i not in used_detections:
                    self._register(det)

            # Handle disappeared
            to_remove = []
            for obj_id in self.tracked_objects:
                if obj_id not in used_ids:
                    self.tracked_objects[obj_id].disappeared_frames += 1
                    if self.tracked_objects[obj_id].disappeared_frames > self.max_disappeared:
                        to_remove.append(obj_id)
            for obj_id in to_remove:
                del self.tracked_objects[obj_id]

        return self.tracked_objects

    def _register(self, detection):
        """Register a new tracked object."""
        self.tracked_objects[self.next_id] = TrackedObject(
            obj_id=self.next_id,
            class_name=detection['class'],
            center=detection['center'],
            bbox=detection['bbox'],
            confidence=detection['confidence']
        )
        self.next_id += 1

    def get_persons(self):
        """Get all tracked persons."""
        return {k: v for k, v in self.tracked_objects.items() if v.class_name == 'person'}

    def get_objects(self):
        """Get all tracked non-person objects."""
        return {k: v for k, v in self.tracked_objects.items() if v.class_name != 'person'}

    def get_disappeared_objects(self):
        """Get objects that have recently disappeared."""
        return {
            k: v for k, v in self.tracked_objects.items()
            if v.disappeared_frames > 5 and v.class_name != 'person'
        }

    def reset(self):
        """Reset all tracking data."""
        self.tracked_objects.clear()
        self.next_id = 0
