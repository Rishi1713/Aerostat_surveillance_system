"""
Automated Test & Verification Suite for Aerostat Surveillance System
Tests Camera Pipeline, HUD Overlay, Gimbal Controller, Telemetry Provider, and Flask Endpoints.
"""
import time
import unittest
import numpy as np

from air_unit import config
from air_unit.camera_stream import CameraStream
from air_unit.overlay_engine import OverlayEngine
from air_unit.gimbal_controller import GimbalController
from air_unit.telemetry_provider import TelemetryProvider
from air_unit.app import app

class TestAerostatSystem(unittest.TestCase):

    def test_01_telemetry_provider(self):
        """Test TelemetryProvider gathers hardware metrics and dynamics."""
        tp = TelemetryProvider()
        health = tp.get_system_health()
        self.assertIn("cpu_percent", health)
        self.assertIn("cpu_temp_c", health)
        self.assertIn("ram_percent", health)
        self.assertIn("unit_id", health)
        print(f"  [PASS] System Health: CPU={health['cpu_percent']}%, Temp={health['cpu_temp_c']}C, RAM={health['ram_percent']}%")

        flight = tp.get_flight_telemetry(gimbal_pan=15.0, gimbal_tilt=-5.0)
        self.assertIn("latitude", flight)
        self.assertIn("longitude", flight)
        self.assertIn("altitude_m", flight)
        self.assertIn("pitch_deg", flight)
        self.assertIn("roll_deg", flight)
        print(f"  [PASS] Flight Dynamics: Alt={flight['altitude_m']}m, Lat={flight['latitude']}, Lon={flight['longitude']}")

    def test_02_gimbal_controller(self):
        """Test Gimbal motion interpolation, bounds clamping, and presets."""
        gc = GimbalController()
        
        # Test Target setting & clamping
        gc.set_target(45.0, -20.0)
        time.sleep(0.1)
        status = gc.get_status()
        self.assertEqual(status["target_pan"], 45.0)
        self.assertEqual(status["target_tilt"], -20.0)

        # Test Clamping outside limit
        gc.set_target(150.0, -80.0)
        status = gc.get_status()
        self.assertEqual(status["target_pan"], config.PAN_MAX_ANGLE)
        self.assertEqual(status["target_tilt"], config.TILT_MIN_ANGLE)

        # Test Presets
        gc.look_preset("down")
        status = gc.get_status()
        self.assertEqual(status["target_tilt"], 45.0)

        # Test Center
        gc.center()
        status = gc.get_status()
        self.assertEqual(status["target_pan"], 0.0)
        self.assertEqual(status["target_tilt"], 0.0)

        # Test Sweep
        gc.start_sweep(-30, 30, 20)
        status = gc.get_status()
        self.assertTrue(status["is_sweeping"])
        gc.stop_sweep()
        status = gc.get_status()
        self.assertFalse(status["is_sweeping"])

        gc.cleanup()
        print("  [PASS] Gimbal Controller: Targets, Presets, Slew Limits & Sweep validated.")

    def test_03_camera_and_overlay(self):
        """Test Camera Frame acquisition and HUD overlay rendering."""
        cam = CameraStream(width=640, height=480)
        time.sleep(0.1) # Wait for capture thread
        frame = cam.get_frame()
        self.assertIsNotNone(frame)
        self.assertEqual(frame.shape[0], 480)
        self.assertEqual(frame.shape[1], 640)

        tp = TelemetryProvider()
        tele = tp.get_full_telemetry(0.0, 0.0, 30.0)
        
        overlay = OverlayEngine()
        hud_frame = overlay.render(frame.copy(), tele)
        self.assertIsNotNone(hud_frame)
        self.assertEqual(hud_frame.shape, frame.shape)

        jpg = cam.encode_jpeg(hud_frame)
        self.assertTrue(len(jpg) > 1000) # Valid compressed JPEG bytes
        cam.stop()
        print(f"  [PASS] Camera & HUD Overlay: Encoded {len(jpg)} bytes JPEG.")

    def test_04_flask_api_endpoints(self):
        """Test Flask REST API endpoints."""
        client = app.test_client()

        # Root
        res = client.get('/')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "ONLINE")

        # Telemetry
        res = client.get('/api/telemetry')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn("system", data)
        self.assertIn("flight", data)
        self.assertIn("gimbal", data)

        # Gimbal absolute control
        res = client.post('/api/gimbal', json={"pan": 25.0, "tilt": 10.0})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["gimbal"]["target_pan"], 25.0)

        # Gimbal relative nudge
        res = client.post('/api/gimbal', json={"pan": 5.0, "tilt": -2.0, "relative": True})
        self.assertEqual(res.status_code, 200)

        # Gimbal center
        res = client.post('/api/gimbal/center')
        self.assertEqual(res.status_code, 200)

        # Snapshot
        res = client.get('/api/snapshot')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.content_type, "image/jpeg")
        self.assertTrue(len(res.data) > 500)

        # Overlay Config
        res = client.post('/api/overlay/config', json={"show_grid": True, "crosshair_style": "mil_dot"})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data["active_config"]["show_grid"])

        print("  [PASS] Flask REST Endpoints: 200 OK across Telemetry, Gimbal, Snapshot, Config.")

if __name__ == '__main__':
    print("=" * 60)
    print("   RUNNING AEROSTAT SURVEILLANCE SYSTEM VERIFICATION TESTS   ")
    print("=" * 60)
    unittest.main(verbosity=2)
