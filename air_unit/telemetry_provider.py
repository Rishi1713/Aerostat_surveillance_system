"""
Aerostat Surveillance System - Telemetry Provider
Collects hardware metrics, system health, and aerostat dynamics telemetry.
"""
import time
import os
import math
import random
import psutil
from . import config

class TelemetryProvider:
    def __init__(self):
        self.start_time = time.time()
        self.last_cpu_percent = 0.0
        self.last_sample_time = 0.0
        self.is_raspberry_pi = self._detect_raspberry_pi()
        
        # Flight dynamics state
        self.base_lat = config.LOCATION_CONFIG.get("latitude", 28.613939)
        self.base_lon = config.LOCATION_CONFIG.get("longitude", 77.209021)
        self.base_alt = config.LOCATION_CONFIG.get("altitude_m", 150.0)
        self.base_heading = config.LOCATION_CONFIG.get("heading_deg", 45.0)

    def _detect_raspberry_pi(self) -> bool:
        """Detect if running on a Raspberry Pi."""
        try:
            if os.path.exists("/proc/device-tree/model"):
                with open("/proc/device-tree/model", "r") as f:
                    return "Raspberry Pi" in f.read()
            if os.path.exists("/sys/firmware/devicetree/base/model"):
                with open("/sys/firmware/devicetree/base/model", "r") as f:
                    return "Raspberry Pi" in f.read()
        except Exception:
            pass
        return False

    def get_cpu_temperature(self) -> float:
        """Get CPU temperature in Celsius with hardware read and fallback."""
        # Method 1: Raspberry Pi thermal zone
        try:
            if os.path.exists("/sys/class/thermal/thermal_zone0/temp"):
                with open("/sys/class/thermal/thermal_zone0/temp", "r") as f:
                    return round(float(f.read().strip()) / 1000.0, 1)
        except Exception:
            pass

        # Method 2: psutil sensors (Linux)
        try:
            if hasattr(psutil, "sensors_temperatures"):
                temps = psutil.sensors_temperatures()
                if temps:
                    for name, entries in temps.items():
                        if entries:
                            return round(entries[0].current, 1)
        except Exception:
            pass

        # Method 3: Dynamic estimation based on CPU load for mock/dev mode
        cpu_load = self.last_cpu_percent or 15.0
        est_temp = 42.0 + (cpu_load * 0.25) + math.sin(time.time() * 0.1) * 0.8
        return round(est_temp, 1)

    def get_system_health(self) -> dict:
        """Get comprehensive hardware health metrics."""
        now = time.time()
        if now - self.last_sample_time > 0.5:
            self.last_cpu_percent = psutil.cpu_percent(interval=None)
            self.last_sample_time = now

        mem = psutil.virtual_memory()
        disk = psutil.disk_usage('/')

        # Calculate uptime
        uptime_sec = int(now - self.start_time)
        hours, rem = divmod(uptime_sec, 3600)
        minutes, seconds = divmod(rem, 60)
        uptime_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"

        return {
            "cpu_percent": round(self.last_cpu_percent, 1),
            "cpu_count": psutil.cpu_count(logical=True),
            "cpu_temp_c": self.get_cpu_temperature(),
            "ram_percent": round(mem.percent, 1),
            "ram_used_mb": round(mem.used / (1024 * 1024), 1),
            "ram_total_mb": round(mem.total / (1024 * 1024), 1),
            "disk_percent": round(disk.percent, 1),
            "uptime_seconds": uptime_sec,
            "uptime_formatted": uptime_str,
            "is_raspberry_pi": self.is_raspberry_pi,
            "unit_id": config.AIR_UNIT_ID,
            "callsign": config.CALLSIGN
        }

    def get_flight_telemetry(self, gimbal_pan: float = 0.0, gimbal_tilt: float = 0.0) -> dict:
        """Get aerostat tethered dynamics & geo coordinates."""
        t = time.time()
        
        # Subtle tether sway dynamics (wave oscillation)
        pitch = math.sin(t * 0.35) * 1.8 + math.sin(t * 0.7) * 0.6
        roll = math.cos(t * 0.28) * 2.2 + math.sin(t * 0.55) * 0.8
        alt_drift = math.sin(t * 0.15) * 0.75
        current_alt = round(self.base_alt + alt_drift, 1)

        # Micro drift in GPS position (simulating wind push on tether)
        drift_lat = math.sin(t * 0.08) * 0.00002
        drift_lon = math.cos(t * 0.06) * 0.00002
        curr_lat = self.base_lat + drift_lat
        curr_lon = self.base_lon + drift_lon

        heading = (self.base_heading + math.sin(t * 0.2) * 3.5) % 360.0

        return {
            "latitude": round(curr_lat, 6),
            "longitude": round(curr_lon, 6),
            "altitude_m": current_alt,
            "pitch_deg": round(pitch, 1),
            "roll_deg": round(roll, 1),
            "heading_deg": round(heading, 1),
            "wind_speed_kts": round(config.LOCATION_CONFIG.get("wind_speed_kts", 6.5) + math.sin(t*0.2)*1.2, 1),
            "gimbal_pan": round(gimbal_pan, 1),
            "gimbal_tilt": round(gimbal_tilt, 1),
            "effective_bearing": round((heading + gimbal_pan) % 360.0, 1),
            "tether_tension_kg": round(42.5 + math.sin(t * 0.3) * 3.8, 1)
        }

    def get_full_telemetry(self, gimbal_pan: float = 0.0, gimbal_tilt: float = 0.0, fps: float = 30.0) -> dict:
        """Aggregate all telemetry into a single payload."""
        return {
            "timestamp": time.time(),
            "system": self.get_system_health(),
            "flight": self.get_flight_telemetry(gimbal_pan, gimbal_tilt),
            "video": {
                "fps": round(fps, 1),
                "resolution": f"{config.FRAME_WIDTH}x{config.FRAME_HEIGHT}",
                "quality": config.JPEG_QUALITY,
                "status": "STREAMING"
            }
        }
