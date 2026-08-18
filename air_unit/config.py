"""
Aerostat Surveillance System - Air Unit Configuration
"""
import os

# Server Network Settings
SERVER_HOST = os.getenv("AEROSTAT_HOST", "0.0.0.0")
SERVER_PORT = int(os.getenv("AEROSTAT_PORT", 5000))

# System Identification
AIR_UNIT_ID = os.getenv("AIR_UNIT_ID", "AEROSTAT-ALPHA-01")
CALLSIGN = "EYE-IN-THE-SKY"

# Camera Configuration
CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", 0))
FRAME_WIDTH = int(os.getenv("FRAME_WIDTH", 1280))
FRAME_HEIGHT = int(os.getenv("FRAME_HEIGHT", 720))
STREAM_FPS = int(os.getenv("STREAM_FPS", 30))
JPEG_QUALITY = int(os.getenv("JPEG_QUALITY", 75))  # 1-100 (lower = lower bandwidth & latency)
USE_SYNTHETIC_FALLBACK = True  # Generate animated tactical video test card if no physical camera found

# Gimbal / Pan-Tilt Servo Configuration
# GPIO Pin Assignment (BCM Pinout for Raspberry Pi)
PAN_SERVO_PIN = int(os.getenv("PAN_SERVO_PIN", 18))    # Hardware PWM0 (Pin 12)
TILT_SERVO_PIN = int(os.getenv("TILT_SERVO_PIN", 19))  # Hardware PWM1 (Pin 35)

# Servo PWM Parameters (Standard 50Hz RC Servos e.g. SG90, MG90S, MG996R)
PWM_FREQUENCY = 50  # Hz
SERVO_MIN_PULSE_US = 500    # 0.5 ms
SERVO_MAX_PULSE_US = 2500   # 2.5 ms
SERVO_CENTER_PULSE_US = 1500 # 1.5 ms

# Gimbal Physical Travel Limits (Degrees)
PAN_MIN_ANGLE = -90.0
PAN_MAX_ANGLE = 90.0
PAN_DEFAULT_ANGLE = 0.0

TILT_MIN_ANGLE = -45.0  # Up
TILT_MAX_ANGLE = 45.0   # Down
TILT_DEFAULT_ANGLE = 0.0

# Slew Rate / Smoothing
GIMBAL_STEP_SPEED_DEFAULT = 3.0  # Degrees per step
GIMBAL_UPDATE_INTERVAL = 0.02   # 50 Hz loop for smooth movement

# HUD & Overlay Defaults
OVERLAY_CONFIG = {
    "show_crosshair": True,
    "crosshair_style": "tactical", # "tactical", "mil_dot", "simple", "brackets"
    "show_timestamp": True,
    "show_fps": True,
    "show_system_health": True,
    "show_coordinates": True,
    "show_compass": True,
    "show_gimbal_angles": True,
    "show_horizon": True,
    "show_grid": False,
    "hud_color": (0, 240, 255),    # BGR format (Tactical Cyan: R=255, G=240, B=0)
    "accent_color": (0, 255, 136), # BGR format (Neon Emerald)
    "warning_color": (0, 165, 255),# BGR format (Amber/Orange)
}

# Geofence & Location Telemetry (Simulated or GPS)
LOCATION_CONFIG = {
    "simulated": True,
    "latitude": 28.613939,
    "longitude": 77.209021,
    "altitude_m": 150.0,
    "wind_speed_kts": 6.5,
    "heading_deg": 45.0,
}
