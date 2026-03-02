"""
YOLOv8 Object Detection Module.
Handles crime-related object detection with bounding boxes and confidence scores.
"""
import cv2
import numpy as np
import time
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# Crime-related COCO classes
CRIME_CLASSES = {
    0: 'person',
    1: 'bicycle',
    2: 'car',
    3: 'motorcycle',
    5: 'bus',
    7: 'truck',
    24: 'backpack',
    25: 'umbrella',
    26: 'handbag',
    27: 'tie',
    28: 'suitcase',
    39: 'bottle',
    41: 'cup',
    42: 'fork',
    43: 'knife',
    44: 'spoon',
    56: 'chair',
    63: 'laptop',
    64: 'mouse',
    66: 'keyboard',
    67: 'cell phone',
    73: 'book',
    76: 'scissors',
}

# Objects that trigger weapon alerts (YOLO COCO doesn't have 'gun' but scissors/knife simulate it)
WEAPON_CLASSES = {'knife', 'scissors'}

# Classes treated as guns for simulation (remote looks like a gun silhouette)
GUN_SIMULATION_CLASSES = set()

# Suspicious objects
SUSPICIOUS_OBJECTS = {'backpack', 'suitcase', 'handbag'}

# Vehicle classes
VEHICLE_CLASSES = {'car', 'motorcycle', 'bus', 'truck', 'bicycle'}

# Colors for different alert levels (BGR)
COLORS = {
    'critical': (0, 0, 255),      # Red
    'high': (0, 69, 255),          # Orange
    'medium': (0, 255, 255),       # Yellow
    'low': (255, 255, 0),          # Cyan
    'person': (0, 255, 0),         # Green
}


class CrimeDetector:
    """YOLOv8-based crime and suspicious activity detector."""

    def __init__(self, model_path='yolov8s.pt', confidence_threshold=0.60):
        self.model = None
        self.model_path = model_path
        self.confidence_threshold = confidence_threshold
        self.detection_latency = 0
        self._initialized = False

    def initialize(self):
        """Load the YOLO model. Call this once before detection."""
        if self._initialized:
            return True
        try:
            from ultralytics import YOLO
            self.model = YOLO(self.model_path)
            self._initialized = True
            logger.info(f"YOLOv8 model loaded: {self.model_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to load YOLO model: {e}")
            return False

    def detect(self, frame):
        """
        Run detection on a frame.
        Returns: list of detections [{'class', 'confidence', 'bbox', 'alert_level'}]
        """
        if not self._initialized:
            if not self.initialize():
                return []

        start_time = time.time()

        try:
            results = self.model(frame, verbose=False, conf=self.confidence_threshold)
            detections = []

            for result in results:
                boxes = result.boxes
                if boxes is None:
                    continue

                for box in boxes:
                    cls_id = int(box.cls[0])
                    confidence = float(box.conf[0])
                    x1, y1, x2, y2 = map(int, box.xyxy[0])

                    # Only keep classes we care about for crime detection
                    if cls_id not in CRIME_CLASSES:
                        continue

                    class_name = CRIME_CLASSES[cls_id]

                    # Determine alert level
                    alert_level = self._get_alert_level(class_name)

                    detections.append({
                        'class': class_name,
                        'class_id': cls_id,
                        'confidence': confidence,
                        'bbox': (x1, y1, x2, y2),
                        'alert_level': alert_level,
                        'center': ((x1 + x2) // 2, (y1 + y2) // 2),
                    })

            self.detection_latency = (time.time() - start_time) * 1000  # ms
            return detections

        except Exception as e:
            logger.error(f"Detection error: {e}")
            return []

    def _get_alert_level(self, class_name):
        """Determine alert level based on detected class."""
        class_lower = class_name.lower()
        if class_lower in WEAPON_CLASSES:
            return 'critical'
        if class_lower in GUN_SIMULATION_CLASSES:
            return 'critical'
        if class_lower in SUSPICIOUS_OBJECTS:
            return 'medium'
        if class_lower in VEHICLE_CLASSES:
            return 'low'
        if class_lower == 'person':
            return 'low'
        return 'low'

    def draw_detections(self, frame, detections):
        """Draw bounding boxes and labels on the frame."""
        annotated = frame.copy()

        for det in detections:
            x1, y1, x2, y2 = det['bbox']
            label = det['class']
            conf = det['confidence']
            alert = det['alert_level']

            color = COLORS.get(alert, COLORS['low'])
            if label == 'person' and alert == 'low':
                color = COLORS['person']

            # Draw bounding box
            thickness = 3 if alert in ('critical', 'high') else 2
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, thickness)

            # Draw label background
            text = f"{label} {conf:.0%}"
            (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1)
            cv2.rectangle(annotated, (x1, y1 - th - 10), (x1 + tw + 10, y1), color, -1)
            cv2.putText(annotated, text, (x1 + 5, y1 - 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

            # Draw alert indicator for critical/high
            if alert in ('critical', 'high'):
                cv2.putText(annotated, "⚠ ALERT", (x1, y2 + 20),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

        return annotated

    def get_crime_detections(self, detections):
        """Filter detections that are crime-related (weapons, suspicious)."""
        return [d for d in detections if d['alert_level'] in ('critical', 'high', 'medium')]


# Global detector instance
_detector_instance = None


def get_detector(model_path='yolov8s.pt', confidence=0.60) -> CrimeDetector:
    """Get or create the global detector instance."""
    global _detector_instance
    if _detector_instance is None:
        _detector_instance = CrimeDetector(model_path, confidence)
        _detector_instance.initialize()
    return _detector_instance
