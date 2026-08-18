"""
Aerostat GCS - Primary Command & Control (C2) Main Window
Integrates C2 Command Header, Telemetry Deck, Surveillance Viewport, Action Dock,
Gimbal Payload Controls, and background streaming & recording pipelines.
"""
import time
import datetime
import winsound
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QFrame, QHBoxLayout, QVBoxLayout, 
    QLabel, QPushButton, QStatusBar, QApplication, QShortcut
)
from PyQt5.QtGui import QKeySequence, QIcon, QFont
from PyQt5.QtCore import Qt, QTimer, pyqtSlot

from .config import config
from .theme_manager import theme_manager
from .network_client import StreamWorker, TelemetryWorker, air_unit_client
from .recorder import recorder
from .widgets.telemetry_panel import TelemetryPanel
from .widgets.gimbal_panel import GimbalPanel
from .widgets.video_player import VideoPlayer
from .widgets.action_dock import ActionDock
from .widgets.settings_dialog import SettingsDialog

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AEROSTAT GCS // Tactical Surveillance & Payload Control")
        self.setMinimumSize(1100, 720)
        self.resize(1360, 840)

        self.mission_start_time = time.time()

        # Build Subsystems
        self.init_ui()
        self.init_network_pipeline()
        self.init_shortcuts()
        self.init_clocks()

        # Connect theme engine
        theme_manager.theme_changed.connect(self._on_theme_changed)
        self.apply_theme()

    def init_ui(self):
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)

        root_layout = QVBoxLayout(central_widget)
        root_layout.setContentsMargins(6, 6, 6, 6)
        root_layout.setSpacing(6)

        # 1. Top C2 Header Bar
        self.header = self._build_header_bar()
        root_layout.addWidget(self.header)

        # 2. Main 3-Column Tactical Workspace
        workspace = QHBoxLayout()
        workspace.setSpacing(6)

        # Left: Telemetry Panel
        self.telemetry_panel = TelemetryPanel()
        workspace.addWidget(self.telemetry_panel)

        # Center: Video Player + Action Dock
        center_col = QVBoxLayout()
        center_col.setSpacing(6)
        
        self.video_player = VideoPlayer()
        center_col.addWidget(self.video_player, 1)

        self.action_dock = ActionDock()
        center_col.addWidget(self.action_dock)

        workspace.addLayout(center_col, 1)

        # Right: Gimbal Controls Panel
        self.gimbal_panel = GimbalPanel()
        workspace.addWidget(self.gimbal_panel)

        root_layout.addLayout(workspace, 1)

        # Status Bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("AEROSTAT Ground Control Station Online - Ready for mission operations.")

    def _build_header_bar(self) -> QFrame:
        header = QFrame()
        header.setObjectName("header-bar")
        header.setFixedHeight(48)

        layout = QHBoxLayout(header)
        layout.setContentsMargins(12, 0, 12, 0)
        layout.setSpacing(14)

        # Left: Brand & Callsign
        self.indicator_dot = QLabel("●")
        self.indicator_dot.setStyleSheet("color: #00e676; font-size: 14px;")
        
        brand_box = QVBoxLayout()
        brand_box.setSpacing(1)
        brand_lbl = QLabel("AEROSTAT <span style='color: #00d2ff;'>GCS</span>")
        brand_lbl.setTextFormat(Qt.RichText)
        brand_lbl.setStyleSheet("font-weight: 800; font-size: 13px; letter-spacing: 1px;")
        self.callsign_lbl = QLabel("PAYLOAD // ALPHA-01")
        self.callsign_lbl.setStyleSheet("font-family: Consolas; font-size: 8px; color: #94a3b8;")
        brand_box.addWidget(brand_lbl)
        brand_box.addWidget(self.callsign_lbl)

        layout.addWidget(self.indicator_dot)
        layout.addLayout(brand_box)

        # Divider
        div1 = QFrame()
        div1.setFrameShape(QFrame.VLine)
        div1.setStyleSheet("color: #243147;")
        layout.addWidget(div1)

        # Link Status & Latency
        self.link_status_lbl = QLabel("CONNECTED")
        self.link_status_lbl.setStyleSheet("font-family: Consolas; font-weight: bold; color: #00e676; font-size: 10px;")
        self.ping_lbl = QLabel("0 ms")
        self.ping_lbl.setStyleSheet("background: rgba(0,210,255,0.12); color: #00d2ff; font-family: Consolas; padding: 2px 6px; border-radius: 3px; font-size: 9px;")
        layout.addWidget(self.link_status_lbl)
        layout.addWidget(self.ping_lbl)

        layout.addStretch()

        # Center: Clocks
        clock_box = QHBoxLayout()
        clock_box.setSpacing(16)
        self.utc_clock_lbl = QLabel("00:00:00 UTC")
        self.utc_clock_lbl.setStyleSheet("font-family: Consolas; font-weight: bold; font-size: 12px; color: #f8fafc;")
        self.met_clock_lbl = QLabel("MET: 00:00:00")
        self.met_clock_lbl.setStyleSheet("font-family: Consolas; font-size: 11px; color: #00d2ff;")
        clock_box.addWidget(self.utc_clock_lbl)
        clock_box.addWidget(self.met_clock_lbl)
        layout.addLayout(clock_box)

        layout.addStretch()

        # Right: Quick Theme Switcher + IP Pill + Settings
        # Quick Theme Toggle (Sun/Moon)
        self.btn_theme_toggle = QPushButton("☀️ LIGHT MODE")
        self.btn_theme_toggle.setToolTip("Quick Toggle between Dark Mode & Light Mode (Hotkey: T)")
        self.btn_theme_toggle.clicked.connect(self._toggle_theme_quick)
        layout.addWidget(self.btn_theme_toggle)

        # IP Pill
        self.btn_ip_pill = QPushButton(f"AIR UNIT: {config.get('air_unit_ip')}:{config.get('air_unit_port')}")
        self.btn_ip_pill.setToolTip("Click to configure Air Unit IP and connection settings")
        self.btn_ip_pill.setStyleSheet("font-family: Consolas; font-size: 10px;")
        self.btn_ip_pill.clicked.connect(self._open_settings)
        layout.addWidget(self.btn_ip_pill)

        # Settings Button
        btn_settings = QPushButton("⚙ SETTINGS")
        btn_settings.clicked.connect(self._open_settings)
        layout.addWidget(btn_settings)

        return header

    def init_network_pipeline(self):
        # 1. Video Streaming Worker
        self.stream_worker = StreamWorker(self)
        self.stream_worker.frame_received.connect(self._on_frame_received)
        self.stream_worker.fps_measured.connect(self.video_player.set_fps)
        self.stream_worker.connection_changed.connect(self._on_stream_connection_changed)
        self.stream_worker.start()

        # 2. Telemetry Worker
        self.telemetry_worker = TelemetryWorker(self)
        self.telemetry_worker.telemetry_updated.connect(self._on_telemetry_updated)
        self.telemetry_worker.link_status.connect(self._on_link_status)
        self.telemetry_worker.start(config.get("telemetry_rate_ms", 500))

        # 3. Action Dock & Video Player Signals
        self.action_dock.snapshot_requested.connect(self._take_snapshot)
        self.action_dock.record_toggled.connect(self._toggle_recording)
        self.action_dock.center_requested.connect(self.gimbal_panel.center)
        self.action_dock.patrol_toggled.connect(self._toggle_patrol)
        self.action_dock.palette_changed.connect(self.video_player.set_palette)
        self.action_dock.reticle_changed.connect(self._on_reticle_changed)
        self.action_dock.zoom_step_requested.connect(self.video_player.adjust_zoom)
        self.action_dock.fullscreen_toggled.connect(self._toggle_fullscreen)
        self.video_player.zoom_changed.connect(self.action_dock.set_zoom_display)

        # 4. Recorder signals
        recorder.recording_tick.connect(lambda sec: self.video_player.set_recording_status(True, sec))
        recorder.snapshot_saved.connect(lambda p: self.status_bar.showMessage(f"Snapshot saved: {p}", 4000))
        recorder.recording_stopped.connect(lambda p, d: self.status_bar.showMessage(f"Recording finalized: {p} ({d}s)", 5000))

    def init_shortcuts(self):
        """Tactical keyboard shortcuts for hands-on-throttle-and-stick (HOTAS) control."""
        shortcuts = [
            ("W", lambda: self.gimbal_panel.nudge(0, -self.gimbal_panel.step_size)),
            ("S", lambda: self.gimbal_panel.nudge(0, self.gimbal_panel.step_size)),
            ("A", lambda: self.gimbal_panel.nudge(-self.gimbal_panel.step_size, 0)),
            ("D", lambda: self.gimbal_panel.nudge(self.gimbal_panel.step_size, 0)),
            ("Up", lambda: self.gimbal_panel.nudge(0, -self.gimbal_panel.step_size)),
            ("Down", lambda: self.gimbal_panel.nudge(0, self.gimbal_panel.step_size)),
            ("Left", lambda: self.gimbal_panel.nudge(-self.gimbal_panel.step_size, 0)),
            ("Right", lambda: self.gimbal_panel.nudge(self.gimbal_panel.step_size, 0)),
            ("Space", self.gimbal_panel.center),
            ("P", self.action_dock._toggle_patrol),
            ("R", self.action_dock._toggle_record),
            ("C", self._take_snapshot),
            ("T", self._toggle_theme_quick),
            ("F11", self._toggle_fullscreen)
        ]

        for key, func in shortcuts:
            sc = QShortcut(QKeySequence(key), self)
            sc.activated.connect(func)

    def init_clocks(self):
        self.clock_timer = QTimer(self)
        self.clock_timer.setInterval(1000)
        self.clock_timer.timeout.connect(self._update_clocks)
        self.clock_timer.start()
        self._update_clocks()

    def _update_clocks(self):
        now = datetime.datetime.utcnow()
        self.utc_clock_lbl.setText(now.strftime("%H:%M:%S UTC"))

        elapsed_sec = int(time.time() - self.mission_start_time)
        hours = elapsed_sec // 3600
        rem = elapsed_sec % 3600
        mins = rem // 60
        secs = rem % 60
        self.met_clock_lbl.setText(f"MET: {hours:02d}:{mins:02d}:{secs:02d}")

    def _on_frame_received(self, frame):
        self.video_player.set_frame(frame)
        if recorder.is_recording:
            recorder.write_frame(frame)

    def _on_stream_connection_changed(self, is_connected: bool, msg: str):
        if is_connected:
            self.status_bar.showMessage(f"Surveillance Video Link Established ({msg})", 3000)
        else:
            self.status_bar.showMessage(f"Warning: {msg}", 3000)

    def _on_telemetry_updated(self, data: dict):
        self.telemetry_panel.update_telemetry(data)
        self.gimbal_panel.sync_gimbal_state(data.get("gimbal", {}))

        sys_data = data.get("system", {})
        if sys_data.get("callsign"):
            self.callsign_lbl.setText(f"{sys_data.get('callsign')} // {sys_data.get('unit_id', 'ALPHA-01')}")

    def _on_link_status(self, is_online: bool, rtt_ms: int):
        if is_online:
            self.indicator_dot.setStyleSheet("color: #00e676; font-size: 14px;")
            self.link_status_lbl.setText("CONNECTED")
            self.link_status_lbl.setStyleSheet("font-family: Consolas; font-weight: bold; color: #00e676; font-size: 10px;")
            self.ping_lbl.setText(f"{rtt_ms} ms")
        else:
            self.indicator_dot.setStyleSheet("color: #ff3d71; font-size: 14px;")
            self.link_status_lbl.setText("DISCONNECTED")
            self.link_status_lbl.setStyleSheet("font-family: Consolas; font-weight: bold; color: #ff3d71; font-size: 10px;")
            self.ping_lbl.setText("TIMEOUT")

    def _take_snapshot(self):
        self.video_player.trigger_flash()
        if config.get("sound_effects", True):
            try:
                winsound.Beep(1800, 40)
            except Exception:
                pass

        # Try high-res direct snapshot
        raw_bytes = air_unit_client.fetch_snapshot()
        if raw_bytes:
            recorder.save_snapshot(raw_bytes=raw_bytes)
        elif self.video_player.current_frame is not None:
            recorder.save_snapshot(frame=self.video_player.current_frame)
        else:
            self.status_bar.showMessage("Snapshot capture failed: No active frame.", 3000)

    def _toggle_recording(self, start: bool):
        if start:
            if config.get("sound_effects", True):
                try:
                    winsound.Beep(1200, 60)
                except Exception:
                    pass
            recorder.start_recording()
            self.video_player.set_recording_status(True, 0)
        else:
            if config.get("sound_effects", True):
                try:
                    winsound.Beep(800, 60)
                except Exception:
                    pass
            recorder.stop_recording()
            self.video_player.set_recording_status(False)

    def _toggle_patrol(self, start: bool):
        air_unit_client.set_sweep(start)
        self.status_bar.showMessage(f"Panoramic Patrol Sweep {'Started' if start else 'Stopped'}.", 3000)

    def _on_reticle_changed(self, style: str):
        if style == "off":
            self.video_player.show_reticle = False
        else:
            self.video_player.show_reticle = True
            self.video_player.reticle_style = style
        self.video_player.update()

    def _toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def _toggle_theme_quick(self):
        theme_manager.toggle_dark_light()
        config.set("theme", theme_manager.current_theme_name)
        config.save()

    def _on_theme_changed(self, theme_name: str):
        self.apply_theme()
        if theme_name == "light":
            self.btn_theme_toggle.setText("🌙 DARK MODE")
        else:
            self.btn_theme_toggle.setText("☀️ LIGHT MODE")
        self.status_bar.showMessage(f"Theme switched to: {theme_manager.current.display_name}", 2500)

    def apply_theme(self):
        qss = theme_manager.get_stylesheet()
        self.setStyleSheet(qss)
        if theme_manager.current_theme_name == "light":
            self.btn_theme_toggle.setText("🌙 DARK MODE")
        else:
            self.btn_theme_toggle.setText("☀️ LIGHT MODE")

    def _open_settings(self):
        dlg = SettingsDialog(self)
        dlg.settings_saved.connect(self._on_settings_applied)
        dlg.exec_()

    def _on_settings_applied(self, new_settings: dict):
        self.stream_worker.set_endpoint(new_settings.get("stream_endpoint", "/video_feed"))
        self.telemetry_worker.set_rate(new_settings.get("telemetry_rate_ms", 500))
        self.gimbal_panel.joystick_widget.set_mode(new_settings.get("joystick_mode", "spring"))
        self.btn_ip_pill.setText(f"AIR UNIT: {new_settings.get('air_unit_ip')}:{new_settings.get('air_unit_port')}")
        self.status_bar.showMessage("Settings applied and synchronized successfully.", 3000)

    def closeEvent(self, event):
        """Clean shutdown of background threads."""
        if recorder.is_recording:
            recorder.stop_recording()
        self.stream_worker.stop()
        self.telemetry_worker.stop()
        event.accept()
