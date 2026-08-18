"""
Aerostat GCS - Video Recorder & Snapshot Engine
Captures high-res still frames and records live surveillance streams locally to disk.
"""
import os
import time
import datetime
import cv2
import numpy as np
import logging
from PyQt5.QtCore import QObject, pyqtSignal, QTimer

from .config import config

logger = logging.getLogger("GCSRecorder")

class StreamRecorder(QObject):
    recording_started = pyqtSignal(str)   # Filepath
    recording_stopped = pyqtSignal(str, int)  # Filepath, duration seconds
    recording_tick = pyqtSignal(int)      # Elapsed seconds
    snapshot_saved = pyqtSignal(str)      # Filepath

    def __init__(self, parent=None):
        super().__init__(parent)
        self.is_recording = False
        self._video_writer = None
        self._current_filepath = None
        self._start_time = 0
        self._frame_count = 0
        self._frame_size = (1280, 720)
        
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._on_tick)

    def write_frame(self, frame: np.ndarray):
        """Called for each incoming live frame."""
        if not self.is_recording or self._video_writer is None or frame is None:
            return

        h, w = frame.shape[:2]
        if (w, h) != self._frame_size:
            frame = cv2.resize(frame, self._frame_size)

        self._video_writer.write(frame)
        self._frame_count += 1

    def start_recording(self, width: int = 1280, height: int = 720) -> str:
        """Starts local video recording to MP4/AVI container."""
        if self.is_recording:
            return self._current_filepath

        rec_dir = config.get("recordings_dir")
        os.makedirs(rec_dir, exist_ok=True)

        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        codec_pref = config.get("recording_codec", "mp4v")
        ext = "mp4" if codec_pref == "mp4v" else "avi"
        filename = f"AEROSTAT_REC_{timestamp}.{ext}"
        self._current_filepath = os.path.join(rec_dir, filename)

        fourcc = cv2.VideoWriter_fourcc(*codec_pref)
        fps = config.get("recording_fps", 30)
        self._frame_size = (width, height)

        self._video_writer = cv2.VideoWriter(self._current_filepath, fourcc, fps, (width, height))
        if not self._video_writer.isOpened():
            # Fallback to MJPG in avi
            fallback_fourcc = cv2.VideoWriter_fourcc(*"MJPG")
            self._current_filepath = os.path.join(rec_dir, f"AEROSTAT_REC_{timestamp}.avi")
            self._video_writer = cv2.VideoWriter(self._current_filepath, fallback_fourcc, fps, (width, height))

        self.is_recording = True
        self._start_time = time.time()
        self._frame_count = 0
        self._timer.start()
        self.recording_started.emit(self._current_filepath)
        logger.info(f"Started video recording: {self._current_filepath}")
        return self._current_filepath

    def stop_recording(self) -> tuple[str, int]:
        """Stops active recording and finalizes container."""
        if not self.is_recording:
            return None, 0

        self.is_recording = False
        self._timer.stop()
        duration = int(time.time() - self._start_time)

        if self._video_writer:
            self._video_writer.release()
            self._video_writer = None

        filepath = self._current_filepath
        self._current_filepath = None
        self.recording_stopped.emit(filepath, duration)
        logger.info(f"Stopped recording: {filepath} ({duration}s, {self._frame_count} frames)")
        return filepath, duration

    def save_snapshot(self, frame: np.ndarray = None, raw_bytes: bytes = None) -> str:
        """Saves a high-resolution snapshot to disk."""
        rec_dir = config.get("recordings_dir")
        os.makedirs(rec_dir, exist_ok=True)

        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"AEROSTAT_SNAPSHOT_{timestamp}.jpg"
        filepath = os.path.join(rec_dir, filename)

        if raw_bytes is not None:
            with open(filepath, "wb") as f:
                f.write(raw_bytes)
        elif frame is not None:
            cv2.imwrite(filepath, frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
        else:
            return None

        self.snapshot_saved.emit(filepath)
        logger.info(f"Snapshot saved: {filepath}")
        return filepath

    def _on_tick(self):
        if self.is_recording:
            elapsed = int(time.time() - self._start_time)
            self.recording_tick.emit(elapsed)

# Global singleton
recorder = StreamRecorder()
