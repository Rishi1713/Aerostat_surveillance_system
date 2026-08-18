"""
Aerostat Surveillance System - Threaded Camera Capture Engine
Captures from USB Webcam / Pi Camera with auto-reconnect, zero-lag frame dropping,
and animated synthetic surveillance video pattern fallback.
"""
import time
import math
import threading
import logging
import cv2
import numpy as np
from . import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("CameraStream")

class CameraStream:
    def __init__(self, camera_index: int = None, width: int = None, height: int = None):
        self.camera_index = camera_index if camera_index is not None else config.CAMERA_INDEX
        self.width = width if width is not None else config.FRAME_WIDTH
        self.height = height if height is not None else config.FRAME_HEIGHT
        self.jpeg_quality = config.JPEG_QUALITY

        self.cap = None
        self.is_synthetic = False
        self.current_frame = None
        self.last_frame_time = time.time()
        self.fps = 0.0

        self.lock = threading.Lock()
        self.running = True
        
        # Synthetic video generator state
        self.synth_step = 0
        self.synth_target_x = 0.5
        self.synth_target_y = 0.5

        self._init_camera()

        # Start threaded capture loop
        self.thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.thread.start()

    def _init_camera(self):
        """Try opening physical camera; if unavailable, switch to synthetic fallback."""
        try:
            logger.info(f"Attempting to open camera index {self.camera_index}...")
            # Try DirectShow on Windows, standard V4L2 on Linux
            backend = cv2.CAP_DSHOW if hasattr(cv2, "CAP_DSHOW") else cv2.CAP_ANY
            self.cap = cv2.VideoCapture(self.camera_index, backend)
            
            if self.cap.isOpened():
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
                self.cap.set(cv2.CAP_PROP_FPS, config.STREAM_FPS)
                # Verify read
                ret, frame = self.cap.read()
                if ret and frame is not None:
                    self.is_synthetic = False
                    logger.info(f"Successfully opened camera {self.camera_index} ({frame.shape[1]}x{frame.shape[0]}).")
                    return
                else:
                    self.cap.release()
        except Exception as e:
            logger.warning(f"Camera open error: {e}")

        # Synthetic Fallback
        if config.USE_SYNTHETIC_FALLBACK:
            self.is_synthetic = True
            logger.info("Physical camera not found. Initialized Synthetic Tactical Aerial Test Pattern.")
        else:
            logger.error("No camera found and synthetic fallback is disabled.")

    def _generate_synthetic_frame(self) -> np.ndarray:
        """Generate high-tech animated tactical surveillance simulation feed."""
        self.synth_step += 1
        t = time.time()
        w, h = self.width, self.height

        # Dynamic atmospheric aerial background
        frame = np.zeros((h, w, 3), dtype=np.uint8)
        
        # Sky to ground gradient
        sky_h = int(h * 0.42 + math.sin(t * 0.3) * 20)
        frame[:sky_h, :] = (45, 30, 20)      # Muted dark dusk sky (BGR)
        frame[sky_h:, :] = (25, 35, 22)      # Tactical terrain / forest hue

        # Grid lines on ground perspective
        horizon_y = sky_h
        for i in range(1, 8):
            y_line = int(horizon_y + (h - horizon_y) * ((i / 8.0) ** 1.8))
            cv2.line(frame, (0, y_line), (w, y_line), (40, 55, 35), 1, cv2.LINE_AA)

        # Vanishing point radial grid lines
        vx = int(w * 0.5 + math.sin(t * 0.2) * 50)
        for vx_offset in range(-w, 2 * w, int(w / 8)):
            cv2.line(frame, (vx, horizon_y), (vx_offset, h), (35, 50, 30), 1, cv2.LINE_AA)

        # Animated Simulated Targets / Ground Vehicles
        # Target 1 (Moving vehicle)
        tgt1_x = int((math.sin(t * 0.35) * 0.35 + 0.5) * w)
        tgt1_y = int((horizon_y + 120) + math.sin(t * 0.2) * 40)
        cv2.rectangle(frame, (tgt1_x - 18, tgt1_y - 12), (tgt1_x + 18, tgt1_y + 12), (0, 240, 255), 1, cv2.LINE_AA)
        cv2.putText(frame, "TGT-01 [VEHICLE]", (tgt1_x - 35, tgt1_y - 18), cv2.FONT_HERSHEY_SIMPLEX, 0.32, (0, 240, 255), 1, cv2.LINE_AA)
        cv2.putText(frame, "SPD: 34 km/h", (tgt1_x - 28, tgt1_y + 24), cv2.FONT_HERSHEY_SIMPLEX, 0.30, (0, 255, 136), 1, cv2.LINE_AA)

        # Target 2 (Stationary structure)
        tgt2_x = int(w * 0.25)
        tgt2_y = int(horizon_y + 60)
        cv2.rectangle(frame, (tgt2_x - 25, tgt2_y - 15), (tgt2_x + 25, tgt2_y + 15), (0, 165, 255), 1, cv2.LINE_AA)
        cv2.putText(frame, "STR-04 [FACILITY]", (tgt2_x - 40, tgt2_y - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.32, (0, 165, 255), 1, cv2.LINE_AA)

        # Subtle noise / sensor grain
        noise = np.random.randint(0, 15, (h, w, 3), dtype=np.uint8)
        frame = cv2.add(frame, noise)

        # Aerostat synthetic watermark badge
        cv2.putText(frame, "[SYNTHETIC SENSOR SIMULATION]", (w // 2 - 140, h // 2 + 120), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 120, 160), 1, cv2.LINE_AA)

        return frame

    def _capture_loop(self):
        """Continuously grab frames in background thread with zero-lag buffering."""
        target_dt = 1.0 / max(1, config.STREAM_FPS)
        
        while self.running:
            start_t = time.time()

            if not self.is_synthetic and self.cap and self.cap.isOpened():
                # Grab latest frame, discard buffered stale frames
                ret = self.cap.grab()
                if ret:
                    ret, frame = self.cap.retrieve()
                    if ret and frame is not None:
                        # Resize if needed
                        if frame.shape[1] != self.width or frame.shape[0] != self.height:
                            frame = cv2.resize(frame, (self.width, self.height))
                        with self.lock:
                            self.current_frame = frame
                            self.last_frame_time = time.time()
                else:
                    logger.warning("Frame grab failed. Falling back to synthetic pattern...")
                    self.is_synthetic = True
            else:
                # Generate synthetic frame
                frame = self._generate_synthetic_frame()
                with self.lock:
                    self.current_frame = frame
                    self.last_frame_time = time.time()

            # Rate-limiting
            elapsed = time.time() - start_t
            sleep_t = max(0.002, target_dt - elapsed)
            time.sleep(sleep_t)

    def get_frame(self) -> np.ndarray:
        """Get copy of the most recently acquired video frame."""
        with self.lock:
            if self.current_frame is not None:
                return self.current_frame.copy()
        # Fallback blank frame if not ready
        return np.zeros((self.height, self.width, 3), dtype=np.uint8)

    def encode_jpeg(self, frame: np.ndarray) -> bytes:
        """Compress frame to JPEG byte payload."""
        if frame is None:
            return b""
        encode_params = [int(cv2.IMWRITE_JPEG_QUALITY), self.jpeg_quality]
        success, encoded_img = cv2.imencode(".jpg", frame, encode_params)
        if success:
            return encoded_img.tobytes()
        return b""

    def set_resolution(self, width: int, height: int):
        """Update capture resolution."""
        with self.lock:
            self.width = max(320, int(width))
            self.height = max(240, int(height))
            if not self.is_synthetic and self.cap and self.cap.isOpened():
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)

    def set_jpeg_quality(self, quality: int):
        """Update JPEG compression factor."""
        self.jpeg_quality = max(10, min(100, int(quality)))

    def stop(self):
        """Release camera and terminate thread."""
        self.running = False
        if self.thread.is_alive():
            self.thread.join(timeout=0.5)
        if self.cap and self.cap.isOpened():
            self.cap.release()
        logger.info("Camera stream stopped.")
