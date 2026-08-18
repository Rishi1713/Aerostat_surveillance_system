# Aerostat Surveillance System 🎈📹

A complete, military/aerospace-grade **Aerostat Video Surveillance & Gimbal Control System** connecting an aerial payload (Raspberry Pi + Camera + Pan/Tilt Gimbal) to a native **PyQt5 Ground Control Station (GCS)** over a shared wireless network.

---

## 🌟 System Highlights

### 🛰️ Air Unit (Aerostat Payload - Raspberry Pi)
- **High-Performance Video Pipeline**: Multi-threaded OpenCV frame acquisition with zero-latency buffer dropping.
- **Defense-Grade Tactical HUD Overlays**:
  - Center reticles & mil-dot crosshairs (Tactical, Mil-Dot, Brackets, Simple).
  - Telemetry banners: UTC timestamp, Mission Elapsed Time (MET), FPS, Resolution.
  - Live hardware metrics: CPU load %, Core temperature °C, RAM utilization %.
  - Geolocation & Aerostat Dynamics: GPS Coordinates (Lat/Lon), Altitude AMSL, Wind speed, Tether tension.
  - Azimuth (Pan °) and Elevation (Tilt °) sliding tapes.
  - Dynamic Artificial Horizon (Pitch/Roll visual indicator).
- **Smooth 2-Axis Pan/Tilt Servo Gimbal Driver**:
  - Hardware PWM support (`pigpio` for jitter-free servo motion, fallback to `RPi.GPIO` / `gpiozero`).
  - Cross-platform simulation mode for developing and testing on non-Pi computers.
  - Slew-rate motion interpolation for smooth transitions without mechanical shudder.
  - Autonomous panoramic patrol/sweep scan.
- **REST & MJPEG Stream Edge Server**: Flask API with full CORS support.

### 💻 Ground Control Station (GCS - Native PyQt5 Desktop Workstation)
- **100% Native Python & PyQt5 Application**: Zero web frontend (no HTML/JS/CSS). Built with custom `QPainter` instruments and rich Qt Style Sheets.
- **Curated Multi-Theme System**:
  - **Dark Ops (Default Dark Mode)**: High-contrast aerospace stealth theme for control rooms (`#0b0f17`, deep slate cards, cyan & emerald accents).
  - **Field Daylight (Light Mode)**: High-visibility sunlight theme for field tablets and outdoor operators (`#f1f5f9`, crisp white cards, sapphire accents).
  - **Tactical NVG Green**: Monochromatic phosphor night-vision theme (`#00ff66` / `#041207`) preserving dark adaptation.
  - **Sentinel Amber (FLIR)**: High-contrast monochrome amber thermal FLIR aesthetic (`#ff9900` / `#120c04`).
  - **Cyber Cobalt (Deep Navy)**: Deep ocean navy (`#050c18` / `#00e5ff`) with electric aqua highlights.
  - **1-Click Quick Theme Switcher** in header bar & hotkey `T`.
- **Custom `QPainter` Avionics Instrumentation**:
  - **Glass-Cockpit EFIS Artificial Horizon**: Pitch ladder (±10°, ±20°, ±30°), roll arc scale, bank triangle pointer, boresight aircraft reticle, and theme-adaptive sky/ground gradient.
  - **360° Azimuth Compass Rose**: Rotating cardinal dial, aerostat heading needle, gimbal line-of-sight vector, and digital readouts.
  - **2D Avionics Virtual Trackpad & Joystick**: Interactive coordinate crosshairs, distance rings, deflection vector line, and illuminated glowing puck.
- **Surveillance Viewport & Live Stream Receiver**:
  - Low-latency `QThread` MJPEG stream decoder.
  - Digital Pan/Zoom (1.0x to 4.0x) with mouse wheel & drag.
  - Video filter palettes (Normal, FLIR White-Hot, Black-Hot, Ironbow Thermal, NVG Green).
  - Synthetic test feed fallback when offline for development & controls testing.
- **Multi-Modal Gimbal Control Deck**:
  - **2D Virtual Joystick Trackpad**: Analog touch/mouse drag control with Spring-Return and Hold modes.
  - **Keyboard Hotkeys (HOTAS)**: `W`/`S` (Tilt Up/Down), `A`/`D` (Pan Left/Right), `Space` (Center), `P` (Patrol), `R` (Record), `C` (Snapshot), `T` (Cycle Theme), `F11` (Fullscreen).
  - **Directional D-Pad**: Fine-step nudges (0.5°, 1°, 5°, 15°).
  - **Direct Angle Sliders & Spinboxes**: Precise pan (-90° to +90°) and tilt (-45° to +45°) targeting.
  - **Quick Look Presets**: 0° Center, Nadir (Straight Down), Level Horizon, 45° Left/Right, 180° Rear.
- **Mission Tools & Recording**:
  - **Instant High-Res Snapshot**: One-click screenshot capture saved directly to disk with visual flash effect.
  - **Local Video Recording**: OpenCV `VideoWriter` recording directly to `.mp4` / `.avi` without consuming Raspberry Pi storage or processing.
- **Settings & Calibration Modal**:
  - Appearance & Theme selection with live descriptions.
  - Air Unit IP & Port configuration with live latency test ping.
  - Servo axis inversion (Invert Pan / Invert Tilt) and slew speed calibration.
  - Granular HUD element visibility toggles.
  - Settings persist in `~/.aerostat_gcs/gcs_settings.json`.

---

## 📐 System Architecture

```
                      +------------------------------------------+
                      |         AIR UNIT (AEROSTAT)              |
                      |                                          |
                      |   +----------------------------------+   |
                      |   | Webcam / Raspberry Pi Camera     |   |
                      |   +-----------------+----------------+   |
                      |                     |                    |
                      |                     v                    |
                      |   +----------------------------------+   |
                      |   | OpenCV Video Pipeline            |   |
                      |   |  - Zero-lag frame grabber        |   |
                      |   |  - Tactical HUD Overlay Engine   |   |
                      |   +-----------------+----------------+   |
                      |                     |                    |
                      |                     v                    |
                      |   +----------------------------------+   |
                      |   | Flask Edge Server (Port 5000)    |   |
                      |   |  - /video_feed (MJPEG Stream)    |   |
                      |   |  - /api/gimbal (PWM Controller)  |   |
                      |   |  - /api/telemetry (Diagnostics)  |   |
                      |   +--------+----------------^--------+   |
                      |            |                |            |
                      |            v                |            |
                      |   +----------------+        |            |
                      |   | 2-Axis Servos  |        |            |
                      |   | (GPIO 18 & 19) |        |            |
                      |   +----------------+        |            |
                      +-----------------------------+------------+
                                                    |
                                       Common Wi-Fi / IP Link
                                                    |
                      +-----------------------------+------------+
                      |       GROUND CONTROL STATION (GCS)       |
                      |           Native PyQt5 Desktop           |
                      |                                          |
                      |   +----------------------------------+   |
                      |   | PyQt5 C2 Window (app.py)         |   |
                      |   |  - QThread MJPEG Stream Worker   |   |
                      |   |  - 2D QPainter Joystick & D-Pad  |   |
                      |   |  - EFIS Horizon & 360° Compass   |   |
                      |   |  - Local Video/Snapshot Recorder |   |
                      |   |  - Multi-Theme Manager (5 Themes)|   |
                      |   |  - Multi-Tab Settings Dialog     |   |
                      |   +----------------------------------+   |
                      +------------------------------------------+
```

---

## 🚀 Quick Start Guide

### 1. Installation & Environment Setup

```bash
# Clone the repository
git clone <repo_url>
cd Aerostat_surveillance_system

# Create and activate virtual environment
python -m venv .venv
.venv\Scripts\activate   # On Windows
source .venv/bin/activate # On Linux/macOS

# Install dependencies
pip install -r air_unit/requirements.txt
pip install PyQt5
```

### 2. Launching the System

#### Option A: Running on Separate Machines (Standard Deployment)
1. **On the Raspberry Pi (Air Unit):**
   ```bash
   python run_air_unit.py
   ```
2. **On the Operator Laptop (Ground Control Station):**
   ```bash
   python run_ground_station.py
   ```

#### Option B: Running Locally on One Laptop (Simulation Mode)
Open two terminal windows:
- **Terminal 1:** `python run_air_unit.py` (Starts Flask edge server on `http://127.0.0.1:5000`)
- **Terminal 2:** `python run_ground_station.py` (Opens native PyQt5 Ground Control Station)

---

## ⌨️ HOTAS Keyboard Hotkeys

| Key | Action |
|-----|--------|
| <kbd>W</kbd> / <kbd>↑</kbd> | Tilt Gimbal Up |
| <kbd>S</kbd> / <kbd>↓</kbd> | Tilt Gimbal Down |
| <kbd>A</kbd> / <kbd>←</kbd> | Pan Gimbal Left |
| <kbd>D</kbd> / <kbd>→</kbd> | Pan Gimbal Right |
| <kbd>SPACE</kbd> | Center Gimbal Payload (0°, 0°) |
| <kbd>P</kbd> | Toggle Autonomous Panoramic Sweep |
| <kbd>R</kbd> | Start / Stop Local Video Recording |
| <kbd>C</kbd> | Capture High-Resolution Snapshot |
| <kbd>T</kbd> | Quick Cycle UI Theme (Dark, Light, NVG, Thermal, Cyber) |
| <kbd>F11</kbd> | Toggle Fullscreen Viewport |

---

## 🧪 Testing & Verification

Run the automated test suites:
```bash
# Verify Air Unit Flask backend, camera pipeline, overlays, and gimbal controller:
python -m unittest test_system.py

# Verify PyQt5 GUI components, theme engine, custom QPainter instruments, and recorder:
python verify_pyqt.py

# Run live system validation check:
python verify_live.py
```
