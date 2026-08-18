"""
Aerostat Surveillance System - Air Unit Edge Server
Flask Application coordinating Video Streaming, HUD Rendering, Gimbal PWM Controls, and Telemetry API.
"""
import time
import os
import signal
import sys
import logging
from flask import Flask, Response, request, jsonify
from flask_cors import CORS

from . import config
from .camera_stream import CameraStream
from .overlay_engine import OverlayEngine
from .gimbal_controller import GimbalController
from .telemetry_provider import TelemetryProvider

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("AirUnitServer")

# Initialize Flask App
app = Flask(__name__)
CORS(app)  # Enable Cross-Origin Resource Sharing for Ground Control Station UI

# Core Subsystems
camera_stream = CameraStream()
overlay_engine = OverlayEngine()
gimbal_controller = GimbalController()
telemetry_provider = TelemetryProvider()

def generate_video_stream(include_overlay: bool = True):
    """Generator yielding MJPEG multipart frame packets for real-time browser streaming."""
    target_dt = 1.0 / max(1, config.STREAM_FPS)
    
    while True:
        start_t = time.time()

        # 1. Grab camera frame
        frame = camera_stream.get_frame()
        
        # 2. Get real-time gimbal positions & telemetry
        gimbal_state = gimbal_controller.get_status()
        telemetry = telemetry_provider.get_full_telemetry(
            gimbal_pan=gimbal_state["pan"],
            gimbal_tilt=gimbal_state["tilt"],
            fps=overlay_engine.measured_fps
        )

        # 3. Render tactical HUD overlay onto frame if requested
        if include_overlay:
            frame = overlay_engine.render(frame, telemetry)

        # 4. Compress to JPEG
        jpg_bytes = camera_stream.encode_jpeg(frame)
        if jpg_bytes:
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + jpg_bytes + b'\r\n')

        # Control streaming rate
        elapsed = time.time() - start_t
        sleep_t = max(0.005, target_dt - elapsed)
        time.sleep(sleep_t)

# ----------------- HTTP Routes -----------------

@app.route('/')
def index():
    """Air Unit Status & Health overview."""
    gimbal_state = gimbal_controller.get_status()
    telemetry = telemetry_provider.get_full_telemetry(gimbal_state["pan"], gimbal_state["tilt"])
    return jsonify({
        "status": "ONLINE",
        "service": "Aerostat Surveillance System - Air Unit",
        "unit_id": config.AIR_UNIT_ID,
        "callsign": config.CALLSIGN,
        "endpoints": {
            "video_stream": "/video_feed",
            "clean_stream": "/raw_feed",
            "telemetry": "/api/telemetry",
            "gimbal_control": "/api/gimbal",
            "gimbal_center": "/api/gimbal/center",
            "gimbal_preset": "/api/gimbal/preset",
            "gimbal_sweep": "/api/gimbal/sweep",
            "snapshot": "/api/snapshot",
            "overlay_config": "/api/overlay/config"
        },
        "telemetry_preview": telemetry
    })

@app.route('/video_feed')
def video_feed():
    """Live tactical MJPEG video stream with HUD overlays."""
    return Response(
        generate_video_stream(include_overlay=True),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )

@app.route('/raw_feed')
def raw_feed():
    """Live clean MJPEG video stream without overlays (for clean recording)."""
    return Response(
        generate_video_stream(include_overlay=False),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )

@app.route('/api/telemetry', methods=['GET'])
def get_telemetry():
    """Returns complete real-time flight, hardware, and gimbal diagnostics."""
    gimbal_state = gimbal_controller.get_status()
    telemetry = telemetry_provider.get_full_telemetry(
        gimbal_pan=gimbal_state["pan"],
        gimbal_tilt=gimbal_state["tilt"],
        fps=overlay_engine.measured_fps
    )
    telemetry["gimbal"] = gimbal_state
    telemetry["camera_mode"] = "SYNTHETIC" if camera_stream.is_synthetic else "HARDWARE"
    return jsonify(telemetry)

@app.route('/api/snapshot', methods=['GET'])
def get_snapshot():
    """Capture instant single JPEG snapshot."""
    clean = request.args.get("clean", "0") == "1"
    frame = camera_stream.get_frame()
    if not clean:
        gimbal_state = gimbal_controller.get_status()
        telemetry = telemetry_provider.get_full_telemetry(
            gimbal_pan=gimbal_state["pan"],
            gimbal_tilt=gimbal_state["tilt"],
            fps=overlay_engine.measured_fps
        )
        frame = overlay_engine.render(frame, telemetry)
    jpg_bytes = camera_stream.encode_jpeg(frame)
    return Response(jpg_bytes, mimetype="image/jpeg")

@app.route('/api/gimbal', methods=['POST'])
def control_gimbal():
    """
    Pan/Tilt gimbal control.
    Payload: {"pan": float, "tilt": float, "relative": bool (optional), "speed": float (optional)}
    """
    data = request.get_json(force=True, silent=True) or {}
    
    if "speed" in data:
        gimbal_controller.set_slew_speed(float(data["speed"]))

    is_relative = data.get("relative", False)
    pan = float(data.get("pan", 0.0))
    tilt = float(data.get("tilt", 0.0))

    if is_relative:
        gimbal_controller.move_relative(pan, tilt)
    else:
        gimbal_controller.set_target(pan, tilt)

    return jsonify({
        "status": "OK",
        "command": "relative" if is_relative else "absolute",
        "gimbal": gimbal_controller.get_status()
    })

@app.route('/api/gimbal/center', methods=['POST'])
def center_gimbal():
    """Reset gimbal to center point."""
    gimbal_controller.center()
    return jsonify({"status": "OK", "message": "Gimbal centered", "gimbal": gimbal_controller.get_status()})

@app.route('/api/gimbal/preset', methods=['POST'])
def preset_gimbal():
    """Move gimbal to look preset (center, down, horizon, left_45, right_45)."""
    data = request.get_json(force=True, silent=True) or {}
    preset = data.get("preset", "center")
    gimbal_controller.look_preset(preset)
    return jsonify({"status": "OK", "preset": preset, "gimbal": gimbal_controller.get_status()})

@app.route('/api/gimbal/sweep', methods=['POST'])
def sweep_gimbal():
    """Control automated panoramic patrol scan."""
    data = request.get_json(force=True, silent=True) or {}
    action = data.get("action", "start")
    
    if action == "start":
        min_p = float(data.get("min_pan", -60.0))
        max_p = float(data.get("max_pan", 60.0))
        speed = float(data.get("speed", 15.0))
        gimbal_controller.start_sweep(min_p, max_p, speed)
        return jsonify({"status": "OK", "sweep": "STARTED", "gimbal": gimbal_controller.get_status()})
    else:
        gimbal_controller.stop_sweep()
        return jsonify({"status": "OK", "sweep": "STOPPED", "gimbal": gimbal_controller.get_status()})

@app.route('/api/gimbal/speed', methods=['POST'])
def speed_gimbal():
    """Set slew speed (deg/sec)."""
    data = request.get_json(force=True, silent=True) or {}
    speed = float(data.get("speed", 45.0))
    gimbal_controller.set_slew_speed(speed)
    return jsonify({"status": "OK", "slew_speed": speed})

@app.route('/api/overlay/config', methods=['POST', 'GET'])
def handle_overlay_config():
    """Get or update HUD overlay rendering flags."""
    if request.method == 'POST':
        data = request.get_json(force=True, silent=True) or {}
        overlay_engine.update_config(data)
        return jsonify({"status": "OK", "active_config": overlay_engine.config})
    return jsonify(overlay_engine.config)

@app.route('/api/camera/config', methods=['POST'])
def handle_camera_config():
    """Update camera resolution and JPEG quality factor."""
    data = request.get_json(force=True, silent=True) or {}
    if "quality" in data:
        camera_stream.set_jpeg_quality(int(data["quality"]))
    if "width" in data and "height" in data:
        camera_stream.set_resolution(int(data["width"]), int(data["height"]))
    return jsonify({
        "status": "OK",
        "quality": camera_stream.jpeg_quality,
        "resolution": f"{camera_stream.width}x{camera_stream.height}"
    })

def cleanup_handler(*args):
    """Graceful shutdown handler."""
    logger.info("Terminating Air Unit Subsystems...")
    camera_stream.stop()
    gimbal_controller.cleanup()
    sys.exit(0)

signal.signal(signal.SIGINT, cleanup_handler)
signal.signal(signal.SIGTERM, cleanup_handler)

def run_server(host: str = config.SERVER_HOST, port: int = config.SERVER_PORT):
    """Entrypoint to run the Air Unit Flask server."""
    logger.info(f"Starting Aerostat Air Unit Server on http://{host}:{port}")
    logger.info(f"Video Stream available at http://{host}:{port}/video_feed")
    app.run(host=host, port=port, threaded=True, debug=False)

if __name__ == '__main__':
    run_server()
