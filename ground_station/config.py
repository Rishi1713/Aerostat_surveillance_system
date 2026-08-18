"""
Aerostat GCS - Configuration & Settings Manager
Persists operator preferences, network configuration, and UI theme options to JSON.
"""
import os
import json
import logging

logger = logging.getLogger("GCSConfig")

class GCSConfig:
    DEFAULT_CONFIG = {
        "air_unit_ip": "127.0.0.1",
        "air_unit_port": 5000,
        "stream_endpoint": "/video_feed",
        "telemetry_rate_ms": 500,
        "theme": "dark",  # "dark", "light", "nvg", "thermal", "cyber"
        "slew_speed": 45.0,
        "invert_pan": False,
        "invert_tilt": False,
        "joystick_mode": "spring",  # "spring", "hold"
        "joystick_sensitivity": 1.0,  # 0.5, 1.0, 2.0
        "step_size": 5.0,
        "crosshair_style": "tactical",  # "tactical", "mil_dot", "brackets", "simple", "grid"
        "show_crosshair": True,
        "show_timestamp": True,
        "show_fps": True,
        "show_system_health": True,
        "show_coordinates": True,
        "show_horizon": True,
        "show_gimbal_angles": True,
        "show_grid": False,
        "recordings_dir": os.path.join(os.path.expanduser("~"), "Aerostat_Captures"),
        "recording_codec": "mp4v",
        "recording_fps": 30,
        "sound_effects": True,
        "font_scale": 1.0
    }

    def __init__(self, config_file: str = None):
        if config_file is None:
            config_dir = os.path.join(os.path.expanduser("~"), ".aerostat_gcs")
            os.makedirs(config_dir, exist_ok=True)
            self.config_path = os.path.join(config_dir, "gcs_settings.json")
        else:
            self.config_path = config_file

        self.data = dict(self.DEFAULT_CONFIG)
        self.load()

        # Ensure recordings directory exists
        os.makedirs(self.data.get("recordings_dir", self.DEFAULT_CONFIG["recordings_dir"]), exist_ok=True)

    def load(self):
        """Loads configuration from JSON file if available."""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                    self.data.update(saved)
                logger.info(f"Loaded GCS settings from {self.config_path}")
            except Exception as e:
                logger.warning(f"Failed to load settings file, using defaults: {e}")
        else:
            self.save()

    def save(self):
        """Saves current configuration to JSON file."""
        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2)
            logger.info(f"Saved GCS settings to {self.config_path}")
        except Exception as e:
            logger.error(f"Failed to save settings to {self.config_path}: {e}")

    def get(self, key: str, default=None):
        return self.data.get(key, default if default is not None else self.DEFAULT_CONFIG.get(key))

    def set(self, key: str, value):
        self.data[key] = value

    def update(self, new_dict: dict):
        self.data.update(new_dict)
        self.save()

    def reset_defaults(self):
        self.data = dict(self.DEFAULT_CONFIG)
        self.save()

    @property
    def base_url(self) -> str:
        ip = self.get("air_unit_ip", "127.0.0.1")
        port = self.get("air_unit_port", 5000)
        return f"http://{ip}:{port}"

# Global singleton
config = GCSConfig()
