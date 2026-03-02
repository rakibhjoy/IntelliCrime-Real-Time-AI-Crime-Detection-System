"""
Evidence Recorder Module.
Saves images and video clips when incidents are detected.
"""
import cv2
import os
import time
import threading
import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class EvidenceRecorder:
    """Records evidence (images and video clips) for detected incidents."""

    def __init__(self, evidence_dir='media/evidence', clip_duration=10):
        self.evidence_dir = Path(evidence_dir)
        self.clip_duration = clip_duration
        self.image_dir = self.evidence_dir / 'images'
        self.video_dir = self.evidence_dir / 'videos'
        self._ensure_dirs()
        self._recording = False
        self._frame_buffer = []
        self._buffer_lock = threading.Lock()

    def _ensure_dirs(self):
        """Create evidence directories if they don't exist."""
        self.image_dir.mkdir(parents=True, exist_ok=True)
        self.video_dir.mkdir(parents=True, exist_ok=True)

    def save_snapshot(self, frame, incident_type='unknown'):
        """Save a snapshot image of the incident."""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{incident_type}_{timestamp}.jpg"
            filepath = self.image_dir / filename
            cv2.imwrite(str(filepath), frame)
            logger.info(f"Evidence snapshot saved: {filepath}")
            return f"evidence/images/{filename}"
        except Exception as e:
            logger.error(f"Failed to save snapshot: {e}")
            return None

    def buffer_frame(self, frame):
        """Add frame to buffer for potential video clip recording."""
        with self._buffer_lock:
            self._frame_buffer.append(frame.copy())
            # Keep buffer limited (clip_duration * ~30fps)
            max_frames = self.clip_duration * 30
            if len(self._frame_buffer) > max_frames:
                self._frame_buffer = self._frame_buffer[-max_frames:]

    def save_video_clip(self, incident_type='unknown', fps=15):
        """Save buffered frames as a video clip."""
        with self._buffer_lock:
            if not self._frame_buffer:
                logger.warning("No frames in buffer to save")
                return None
            frames = list(self._frame_buffer)

        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{incident_type}_{timestamp}.mp4"
            filepath = self.video_dir / filename

            h, w = frames[0].shape[:2]
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            writer = cv2.VideoWriter(str(filepath), fourcc, fps, (w, h))

            for frame in frames:
                writer.write(frame)
            writer.release()

            logger.info(f"Evidence video saved: {filepath} ({len(frames)} frames)")
            return f"evidence/videos/{filename}"
        except Exception as e:
            logger.error(f"Failed to save video clip: {e}")
            return None

    def save_evidence_async(self, frame, incident_type='unknown'):
        """Save snapshot and video clip in background threads."""
        # Save snapshot immediately
        image_path = self.save_snapshot(frame, incident_type)

        # Save video clip in background
        thread = threading.Thread(
            target=self.save_video_clip,
            args=(incident_type,),
            daemon=True
        )
        thread.start()

        return image_path


# Global recorder instance
_recorder_instance = None


def get_recorder(evidence_dir=None) -> EvidenceRecorder:
    """Get or create the global recorder instance."""
    global _recorder_instance
    if _recorder_instance is None:
        if evidence_dir:
            _recorder_instance = EvidenceRecorder(evidence_dir=evidence_dir)
        else:
            _recorder_instance = EvidenceRecorder()
    return _recorder_instance
