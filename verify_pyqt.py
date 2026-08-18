"""
Aerostat Surveillance System - Automated PyQt5 Verification Suite
Validates Qt GUI components, Theme Switching across all 5 themes,
Custom QPainter instruments, Video Player pipeline, and Settings Dialog.
"""
import os
import sys
import unittest
import numpy as np

# Set offscreen platform for headless test execution
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt

# Ensure QApplication instance exists
app = QApplication.instance()
if app is None:
    app = QApplication(sys.argv)

from ground_station.config import config
from ground_station.theme_manager import theme_manager
from ground_station.widgets.artificial_horizon import ArtificialHorizon
from ground_station.widgets.compass_widget import CompassWidget
from ground_station.widgets.joystick_widget import JoystickWidget
from ground_station.widgets.video_player import VideoPlayer
from ground_station.widgets.telemetry_panel import TelemetryPanel
from ground_station.widgets.gimbal_panel import GimbalPanel
from ground_station.widgets.action_dock import ActionDock
from ground_station.widgets.settings_dialog import SettingsDialog
from ground_station.main_window import MainWindow
from ground_station.recorder import recorder

class TestPyQtGroundStation(unittest.TestCase):

    def test_01_config_manager(self):
        """Test GCS configuration load, update, and base URL properties."""
        self.assertEqual(config.get("air_unit_port"), 5000)
        self.assertIn("http://", config.base_url)
        
        config.set("theme", "light")
        self.assertEqual(config.get("theme"), "light")
        config.set("theme", "dark")
        print("  [PASS] Config Manager: Defaults, dynamic updates & base URL validated.")

    def test_02_theme_manager(self):
        """Test multi-theme engine across all 5 themes and QSS generation."""
        themes = ["dark", "light", "nvg", "thermal", "cyber"]
        for t in themes:
            theme_manager.set_theme(t)
            self.assertEqual(theme_manager.current_theme_name, t)
            qss = theme_manager.get_stylesheet()
            self.assertTrue(len(qss) > 200, f"QSS generation failed for theme {t}")
            self.assertIsNotNone(theme_manager.current.horizon_sky)
            self.assertIsNotNone(theme_manager.current.aircraft_symbol)
        
        # Test Dark/Light toggle
        theme_manager.set_theme("dark")
        theme_manager.toggle_dark_light()
        self.assertEqual(theme_manager.current_theme_name, "light")
        theme_manager.toggle_dark_light()
        self.assertEqual(theme_manager.current_theme_name, "dark")
        print(f"  [PASS] Theme Engine: Validated all 5 themes ({', '.join(themes)}) & QSS generation.")

    def test_03_custom_instruments(self):
        """Test QPainter avionics instruments (Horizon, Compass, Joystick)."""
        horizon = ArtificialHorizon()
        horizon.resize(200, 120)
        horizon.set_attitude(15.0, -10.0)
        self.assertEqual(horizon.pitch, 15.0)
        self.assertEqual(horizon.roll, -10.0)
        horizon.repaint()

        compass = CompassWidget()
        compass.resize(140, 140)
        compass.set_heading_and_bearing(45.0, 60.0)
        self.assertEqual(compass.heading, 45.0)
        self.assertEqual(compass.bearing, 60.0)
        compass.repaint()

        joystick = JoystickWidget()
        joystick.resize(140, 140)
        joystick.set_normalized_position(0.5, -0.5)
        self.assertAlmostEqual(joystick.norm_x, 0.5)
        self.assertAlmostEqual(joystick.norm_y, -0.5)
        joystick.reset_to_center()
        self.assertEqual(joystick.norm_x, 0.0)
        self.assertEqual(joystick.norm_y, 0.0)
        joystick.repaint()
        print("  [PASS] Custom QPainter Instruments: Horizon, Compass & Joystick rendered without error.")

    def test_04_video_player_and_recorder(self):
        """Test VideoPlayer rendering, digital zoom, palette filters, and recording."""
        player = VideoPlayer()
        player.resize(640, 360)
        
        # Test Synthetic Offline Rendering
        player.repaint()

        # Test Frame Injection
        dummy_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        dummy_frame[:] = (50, 100, 150)
        player.set_frame(dummy_frame)
        self.assertIsNotNone(player.current_frame)
        player.repaint()

        # Test Zoom
        player.set_zoom(2.5)
        self.assertEqual(player.zoom, 2.5)
        player.set_zoom(1.0)

        # Test Palette Filters
        for pal in ["normal", "white_hot", "black_hot", "ironbow", "nvg"]:
            player.set_palette(pal)
            player.repaint()

        # Test Snapshot & Recording
        snap_path = recorder.save_snapshot(frame=dummy_frame)
        self.assertTrue(os.path.exists(snap_path))
        if os.path.exists(snap_path):
            os.remove(snap_path)

        rec_path = recorder.start_recording(width=640, height=480)
        recorder.write_frame(dummy_frame)
        final_path, dur = recorder.stop_recording()
        self.assertTrue(os.path.exists(final_path))
        if os.path.exists(final_path):
            os.remove(final_path)

        print("  [PASS] Video Player & Recorder: Digital zoom, 5 palette filters & disk capture verified.")

    def test_05_main_window_integration(self):
        """Test complete MainWindow orchestration and child docks."""
        win = MainWindow()
        win.show()
        
        # Test Telemetry update
        sample_telemetry = {
            "system": {"cpu_percent": 24.5, "cpu_temp_c": 48.2, "ram_percent": 42.0, "unit_id": "TEST-01", "callsign": "ALPHA"},
            "flight": {"pitch_deg": 3.2, "roll_deg": -1.1, "heading_deg": 180.0, "effective_bearing": 185.0, "latitude": 28.6139, "longitude": 77.2090, "altitude_m": 155.0, "wind_speed_kts": 7.0, "tether_tension_kg": 45.0},
            "gimbal": {"pan": 10.0, "tilt": -5.0, "target_pan": 10.0, "target_tilt": -5.0, "backend": "SIMULATED PWM"}
        }
        win._on_telemetry_updated(sample_telemetry)
        
        self.assertEqual(win.telemetry_panel.cpu_val.text(), "24.5%")
        self.assertEqual(win.telemetry_panel.temp_val.text(), "48.2 °C")
        self.assertEqual(win.gimbal_panel.pan_val_lbl.text(), "+10.0°")

        # Test Theme Toggle
        win._toggle_theme_quick()
        self.assertEqual(theme_manager.current_theme_name, "light")
        win._toggle_theme_quick()
        self.assertEqual(theme_manager.current_theme_name, "dark")

        # Test Settings Dialog
        dlg = SettingsDialog(win)
        self.assertIsNotNone(dlg)

        win.stream_worker.stop()
        win.telemetry_worker.stop()
        win.close()
        print("  [PASS] MainWindow: Layout integration, telemetry synchronization & UI reactivity verified.")

if __name__ == "__main__":
    suite = unittest.TestLoader().loadTestsFromTestCase(TestPyQtGroundStation)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    app.quit()
    sys.exit(0 if result.wasSuccessful() else 1)
