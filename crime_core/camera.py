"""
USB Camera Manager - Plug-and-Play camera integration.
Uses OpenCV to capture frames from any USB camera.
"""
import cv2
import threading
import time
import logging

logger = logging.getLogger(__name__)


class CameraManager:
    """Manages USB camera capture with thread-safe frame access."""

    def __init__(self, device_index=0, width=640, height=480):
        self.device_index = device_index
        self.width = width
        self.height = height
        self.capture = None
        self.is_running = False
        self.current_frame = None
        self.lock = threading.Lock()
        self.thread = None
        self.fps = 0
        self._frame_count = 0
        self._fps_start_time = time.time()

    def start(self):
        """Start camera capture in a background thread."""
        if self.is_running:
            logger.warning("Camera already running")
            return True

        # Try DirectShow first on Windows (faster initialization)
        self.capture = cv2.VideoCapture(self.device_index, cv2.CAP_DSHOW)
        if not self.capture.isOpened():
            # Fallback to default backend
            self.capture = cv2.VideoCapture(self.device_index)
            if not self.capture.isOpened():
                logger.error(f"Cannot open camera at index {self.device_index}")
                return False

        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self.capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        # Read one test frame to verify camera works
        ret, test_frame = self.capture.read()
        if not ret or test_frame is None:
            logger.error(f"Camera {self.device_index} opened but cannot read frames")
            self.capture.release()
            self.capture = None
            return False

        # Store the first frame immediately so stream doesn't start blank
        with self.lock:
            self.current_frame = cv2.resize(test_frame, (self.width, self.height))

        self.is_running = True
        self.thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.thread.start()
        logger.info(f"Camera {self.device_index} started successfully (frame verified)")
        return True

    def stop(self):
        """Stop camera capture."""
        self.is_running = False
        if self.thread:
            self.thread.join(timeout=3)
        if self.capture:
            self.capture.release()
            self.capture = None
        self.current_frame = None
        logger.info(f"Camera {self.device_index} stopped")

    def _capture_loop(self):
        """Background thread to continuously read frames."""
        while self.is_running:
            if self.capture and self.capture.isOpened():
                ret, frame = self.capture.read()
                if ret:
                    frame = cv2.resize(frame, (self.width, self.height))
                    with self.lock:
                        self.current_frame = frame

                    # Calculate FPS
                    self._frame_count += 1
                    elapsed = time.time() - self._fps_start_time
                    if elapsed >= 1.0:
                        self.fps = self._frame_count / elapsed
                        self._frame_count = 0
                        self._fps_start_time = time.time()
                else:
                    logger.warning("Failed to read frame")
                    time.sleep(0.1)
            else:
                time.sleep(0.1)

    def get_frame(self):
        """Get the latest frame (thread-safe)."""
        with self.lock:
            if self.current_frame is not None:
                return self.current_frame.copy()
        return None

    def get_jpeg_frame(self, quality=80):
        """Get the latest frame as JPEG bytes."""
        frame = self.get_frame()
        if frame is not None:
            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
            _, buffer = cv2.imencode('.jpg', frame, encode_param)
            return buffer.tobytes()
        return None

    @property
    def is_active(self):
        return self.is_running and self.capture is not None and self.capture.isOpened()

    @staticmethod
    def list_cameras(max_check=5):
        """Detect available USB cameras."""
        available = []
        for i in range(max_check):
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                available.append(i)
                cap.release()
        return available


# Global camera instance
_camera_instance = None
_camera_lock = threading.Lock()


def get_camera(device_index=0) -> CameraManager:
    """Get or create the global camera instance."""
    global _camera_instance
    with _camera_lock:
        if _camera_instance is None or _camera_instance.device_index != device_index:
            if _camera_instance:
                _camera_instance.stop()
            _camera_instance = CameraManager(device_index=device_index)
    return _camera_instance


def release_camera():
    """Release the global camera instance."""
    global _camera_instance
    with _camera_lock:
        if _camera_instance:
            _camera_instance.stop()
            _camera_instance = None
