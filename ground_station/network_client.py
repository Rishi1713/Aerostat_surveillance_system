"""
Aerostat GCS - Network & Streaming Communication Client
Manages background video streaming (MJPEG worker thread), telemetry polling, and REST commands to the Air Unit.
"""
import time
import requests
import numpy as np
import cv2
import logging
from concurrent.futures import ThreadPoolExecutor
from PyQt5.QtCore import QThread, QObject, pyqtSignal, QTimer

from .config import config

logger = logging.getLogger("GCSNetwork")

class StreamWorker(QThread):
    """Background worker thread capturing MJPEG live stream from Air Unit Flask server."""
    frame_received = pyqtSignal(object)       # Emits numpy ndarray (BGR frame)
    connection_changed = pyqtSignal(bool, str) # Emits (is_connected, message)
    fps_measured = pyqtSignal(float)          # Emits measured client FPS

    def __init__(self, parent=None):
        super().__init__(parent)
        self._running = True
        self.endpoint = config.get("stream_endpoint", "/video_feed")
        self.is_connected = False
        self._frame_count = 0
        self._last_fps_time = time.time()

    def set_endpoint(self, endpoint: str):
        """Switch stream endpoint (e.g., /video_feed vs /raw_feed)."""
        self.endpoint = endpoint

    def stop(self):
        self._running = False
        self.wait(1500)

    def run(self):
        while self._running:
            url = f"{config.base_url}{self.endpoint}"
            try:
                logger.info(f"Connecting to MJPEG stream at {url}...")
                resp = requests.get(url, stream=True, timeout=4.0)
                if resp.status_code == 200:
                    if not self.is_connected:
                        self.is_connected = True
                        self.connection_changed.emit(True, f"Connected to {config.base_url}")
                    
                    bytes_buffer = b""
                    for chunk in resp.iter_content(chunk_size=4096):
                        if not self._running:
                            break
                        bytes_buffer += chunk
                        
                        # Find JPEG delimiters
                        start_idx = bytes_buffer.find(b'\xff\xd8')
                        end_idx = bytes_buffer.find(b'\xff\xd9')
                        
                        if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
                            jpg_data = bytes_buffer[start_idx:end_idx + 2]
                            bytes_buffer = bytes_buffer[end_idx + 2:]
                            
                            # Decode image
                            frame = cv2.imdecode(np.frombuffer(jpg_data, dtype=np.uint8), cv2.IMREAD_COLOR)
                            if frame is not None:
                                self.frame_received.emit(frame)
                                self._track_fps()
                else:
                    if self.is_connected:
                        self.is_connected = False
                        self.connection_changed.emit(False, f"HTTP Error: {resp.status_code}")
                    time.sleep(2.0)
            except Exception as e:
                if self.is_connected or self._running:
                    self.is_connected = False
                    self.connection_changed.emit(False, f"Link Disconnected: {str(e)[:40]}")
                time.sleep(2.5)

    def _track_fps(self):
        self._frame_count += 1
        now = time.time()
        dt = now - self._last_fps_time
        if dt >= 1.0:
            fps = self._frame_count / dt
            self.fps_measured.emit(fps)
            self._frame_count = 0
            self._last_fps_time = now


class TelemetryWorker(QObject):
    """Timer-driven worker polling real-time telemetry diagnostics from Air Unit."""
    telemetry_updated = pyqtSignal(dict)
    link_status = pyqtSignal(bool, int)  # (is_online, ping_rtt_ms)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll_telemetry)
        self.interval_ms = config.get("telemetry_rate_ms", 500)
        self.executor = ThreadPoolExecutor(max_workers=2)
        self._is_polling = False

    def start(self, interval_ms: int = None):
        if interval_ms:
            self.interval_ms = interval_ms
        self.timer.start(self.interval_ms)

    def stop(self):
        self.timer.stop()
        self.executor.shutdown(wait=False)

    def set_rate(self, interval_ms: int):
        self.interval_ms = interval_ms
        if self.timer.isActive():
            self.timer.start(self.interval_ms)

    def poll_telemetry(self):
        if self._is_polling:
            return
        self._is_polling = True
        self.executor.submit(self._fetch_telemetry_async)

    def _fetch_telemetry_async(self):
        t0 = time.time()
        url = f"{config.base_url}/api/telemetry"
        try:
            resp = requests.get(url, timeout=1.5)
            rtt = int((time.time() - t0) * 1000)
            if resp.status_code == 200:
                data = resp.json()
                self.telemetry_updated.emit(data)
                self.link_status.emit(True, rtt)
            else:
                self.link_status.emit(False, 0)
        except Exception:
            self.link_status.emit(False, 0)
        finally:
            self._is_polling = False


class AirUnitClient:
    """REST API client dispatching commands to the Flask Air Unit."""

    def __init__(self):
        self.executor = ThreadPoolExecutor(max_workers=3)

    def send_gimbal_command(self, pan: float, tilt: float, relative: bool = True):
        payload = {"pan": pan, "tilt": tilt, "relative": relative}
        self._post_async(f"{config.base_url}/api/gimbal", payload)

    def center_gimbal(self):
        self._post_async(f"{config.base_url}/api/gimbal/center", {})

    def set_preset(self, preset_name: str):
        payload = {"preset": preset_name}
        self._post_async(f"{config.base_url}/api/gimbal/preset", payload)

    def set_sweep(self, start: bool, min_pan: float = -60.0, max_pan: float = 60.0, speed: float = 15.0):
        payload = {
            "action": "start" if start else "stop",
            "min_pan": min_pan,
            "max_pan": max_pan,
            "speed": speed
        }
        self._post_async(f"{config.base_url}/api/gimbal/sweep", payload)

    def set_slew_speed(self, speed_deg_sec: float):
        payload = {"speed": speed_deg_sec}
        self._post_async(f"{config.base_url}/api/gimbal/speed", payload)

    def sync_overlay_config(self, overlay_dict: dict):
        self._post_async(f"{config.base_url}/api/overlay/config", overlay_dict)

    def test_connection(self, ip: str, port: int) -> tuple[bool, str, int]:
        """Synchronous connection test for Settings modal."""
        t0 = time.time()
        url = f"http://{ip}:{port}/"
        try:
            resp = requests.get(url, timeout=2.0)
            rtt = int((time.time() - t0) * 1000)
            if resp.status_code == 200:
                data = resp.json()
                callsign = data.get("callsign", "PAYLOAD")
                unit_id = data.get("unit_id", "ALPHA-01")
                return True, f"Link Active: {callsign} // {unit_id}", rtt
            return False, f"Server responded with HTTP {resp.status_code}", rtt
        except Exception as e:
            return False, f"Connection failed: {str(e)[:50]}", 0

    def fetch_snapshot(self) -> bytes:
        """Fetches high-res uncompressed frame directly from Air Unit."""
        try:
            resp = requests.get(f"{config.base_url}/api/snapshot", timeout=3.0)
            if resp.status_code == 200:
                return resp.content
        except Exception as e:
            logger.warning(f"Direct snapshot fetch failed: {e}")
        return None

    def _post_async(self, url: str, json_data: dict):
        self.executor.submit(self._post_worker, url, json_data)

    def _post_worker(self, url: str, json_data: dict):
        try:
            requests.post(url, json=json_data, timeout=1.0)
        except Exception as e:
            logger.debug(f"POST {url} failed: {e}")

# Global client
air_unit_client = AirUnitClient()
