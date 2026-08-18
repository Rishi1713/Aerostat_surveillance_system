"""
Aerostat GCS - Multi-Tab Settings Configuration Dialog
Allows full customization of themes (Dark, Light, NVG, Thermal, Cyber),
network IP, gimbal calibration, HUD overlay visibility, and recording destinations.
"""
import os
from PyQt5.QtWidgets import (
    QDialog, QTabWidget, QWidget, QVBoxLayout, QHBoxLayout, 
    QGridLayout, QLabel, QLineEdit, QSpinBox, QSlider, QCheckBox, 
    QRadioButton, QComboBox, QPushButton, QFileDialog, QFrame, 
    QMessageBox, QButtonGroup
)
from PyQt5.QtCore import Qt, pyqtSignal

from ..config import config
from ..theme_manager import theme_manager
from ..network_client import air_unit_client

class SettingsDialog(QDialog):
    settings_saved = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("AEROSTAT GCS // SYSTEM & NETWORK SETTINGS")
        self.setFixedSize(560, 480)
        self.setModal(True)

        self.init_ui()
        self.load_from_config()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # Dialog Title Header
        header_layout = QHBoxLayout()
        icon_lbl = QLabel("⚙")
        icon_lbl.setStyleSheet("color: #00d2ff; font-size: 16px; font-weight: bold;")
        title_lbl = QLabel("GROUND CONTROL STATION CONFIGURATION")
        title_lbl.setProperty("class", "panel-title")
        header_layout.addWidget(icon_lbl)
        header_layout.addWidget(title_lbl)
        header_layout.addStretch()
        main_layout.addLayout(header_layout)

        # Tab Widget
        self.tabs = QTabWidget()
        
        self.tab_appearance = QWidget()
        self.tab_network = QWidget()
        self.tab_gimbal = QWidget()
        self.tab_overlay = QWidget()
        self.tab_recording = QWidget()

        self.tabs.addTab(self.tab_appearance, "🎨 THEMES & UI")
        self.tabs.addTab(self.tab_network, "🌐 NETWORK & IP")
        self.tabs.addTab(self.tab_gimbal, "🕹️ GIMBAL SERVO")
        self.tabs.addTab(self.tab_overlay, "🎯 HUD OVERLAYS")
        self.tabs.addTab(self.tab_recording, "🎥 RECORDING")

        self._build_appearance_tab()
        self._build_network_tab()
        self._build_gimbal_tab()
        self._build_overlay_tab()
        self._build_recording_tab()

        main_layout.addWidget(self.tabs)

        # Footer Action Buttons
        footer = QHBoxLayout()
        btn_defaults = QPushButton("RESTORE DEFAULTS")
        btn_defaults.clicked.connect(self._reset_defaults)
        
        btn_cancel = QPushButton("CANCEL")
        btn_cancel.clicked.connect(self.reject)
        
        btn_save = QPushButton("APPLY & SAVE")
        btn_save.setProperty("class", "btn-primary")
        btn_save.clicked.connect(self._save_and_apply)

        footer.addWidget(btn_defaults)
        footer.addStretch()
        footer.addWidget(btn_cancel)
        footer.addWidget(btn_save)
        main_layout.addLayout(footer)

    def _build_appearance_tab(self):
        layout = QVBoxLayout(self.tab_appearance)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        # Theme Selection
        theme_box = QFrame()
        theme_box.setProperty("class", "gcs-card")
        tb_layout = QVBoxLayout(theme_box)

        lbl = QLabel("OPERATIONAL UI THEME")
        lbl.setProperty("class", "section-title")
        tb_layout.addWidget(lbl)

        self.theme_combo = QComboBox()
        for key, p in theme_manager.THEMES.items():
            self.theme_combo.addItem(f"{p.display_name} - {p.description}", key)
        self.theme_combo.currentIndexChanged.connect(self._on_theme_preview)
        tb_layout.addWidget(self.theme_combo)

        self.theme_desc_lbl = QLabel("")
        self.theme_desc_lbl.setProperty("class", "metric-label")
        tb_layout.addWidget(self.theme_desc_lbl)
        layout.addWidget(theme_box)

        # UI Preferences
        pref_box = QFrame()
        pref_box.setProperty("class", "gcs-card")
        pb_layout = QVBoxLayout(pref_box)

        lbl_pref = QLabel("SYSTEM FEEDBACK & AUDIO")
        lbl_pref.setProperty("class", "section-title")
        pb_layout.addWidget(lbl_pref)

        self.chk_sound = QCheckBox("Enable Tactical Audio Feedback (Clicks, Shutter, Link Alerts)")
        pb_layout.addWidget(self.chk_sound)
        layout.addWidget(pref_box)

        layout.addStretch()

    def _build_network_tab(self):
        layout = QVBoxLayout(self.tab_network)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        # IP & Port Card
        ip_card = QFrame()
        ip_card.setProperty("class", "gcs-card")
        ip_layout = QVBoxLayout(ip_card)

        lbl = QLabel("AIR UNIT EDGE SERVER ADDRESS")
        lbl.setProperty("class", "section-title")
        ip_layout.addWidget(lbl)

        row_ip = QHBoxLayout()
        self.ip_input = QLineEdit()
        self.ip_input.setPlaceholderText("127.0.0.1 or 192.168.1.105")
        self.port_input = QSpinBox()
        self.port_input.setRange(1, 65535)
        self.port_input.setValue(5000)
        self.btn_test_link = QPushButton("TEST LINK")
        self.btn_test_link.setProperty("class", "btn-primary")
        self.btn_test_link.clicked.connect(self._test_connection)

        row_ip.addWidget(QLabel("IP:"))
        row_ip.addWidget(self.ip_input, 2)
        row_ip.addWidget(QLabel("PORT:"))
        row_ip.addWidget(self.port_input, 1)
        row_ip.addWidget(self.btn_test_link)
        ip_layout.addLayout(row_ip)

        self.link_result_lbl = QLabel("Enter Raspberry Pi Air Unit IP over Wi-Fi, Ethernet, or USB hotspot.")
        self.link_result_lbl.setProperty("class", "metric-label")
        ip_layout.addWidget(self.link_result_lbl)
        layout.addWidget(ip_card)

        # Protocol & Rate Card
        proto_card = QFrame()
        proto_card.setProperty("class", "gcs-card")
        proto_layout = QVBoxLayout(proto_card)

        p_lbl = QLabel("STREAMING PROTOCOL & TELEMETRY RATE")
        p_lbl.setProperty("class", "section-title")
        proto_layout.addWidget(p_lbl)

        row_p = QHBoxLayout()
        row_p.addWidget(QLabel("STREAM:"))
        self.stream_endpoint_combo = QComboBox()
        self.stream_endpoint_combo.addItem("Low-Latency Tactical Stream (with HUD)", "/video_feed")
        self.stream_endpoint_combo.addItem("Clean Video Stream (No Overlays)", "/raw_feed")
        row_p.addWidget(self.stream_endpoint_combo, 2)
        proto_layout.addLayout(row_p)

        row_t = QHBoxLayout()
        row_t.addWidget(QLabel("TELEMETRY RATE:"))
        self.telemetry_rate_combo = QComboBox()
        self.telemetry_rate_combo.addItem("5 Hz (200 ms - High Precision)", 200)
        self.telemetry_rate_combo.addItem("2 Hz (500 ms - Balanced)", 500)
        self.telemetry_rate_combo.addItem("1 Hz (1000 ms - Low Bandwidth)", 1000)
        row_t.addWidget(self.telemetry_rate_combo, 2)
        proto_layout.addLayout(row_t)

        layout.addWidget(proto_card)
        layout.addStretch()

    def _build_gimbal_tab(self):
        layout = QVBoxLayout(self.tab_gimbal)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        # Slew Speed Card
        slew_card = QFrame()
        slew_card.setProperty("class", "gcs-card")
        slew_layout = QVBoxLayout(slew_card)

        lbl = QLabel("GIMBAL SLEW SPEED (°/sec)")
        lbl.setProperty("class", "section-title")
        slew_layout.addWidget(lbl)

        row_s = QHBoxLayout()
        self.slew_slider = QSlider(Qt.Horizontal)
        self.slew_slider.setRange(10, 120)
        self.slew_slider.setValue(45)
        self.slew_val_lbl = QLabel("45°/s")
        self.slew_val_lbl.setProperty("class", "metric-value")
        self.slew_slider.valueChanged.connect(lambda v: self.slew_val_lbl.setText(f"{v}°/s"))

        row_s.addWidget(self.slew_slider)
        row_s.addWidget(self.slew_val_lbl)
        slew_layout.addLayout(row_s)
        layout.addWidget(slew_card)

        # Inversion Card
        inv_card = QFrame()
        inv_card.setProperty("class", "gcs-card")
        inv_layout = QVBoxLayout(inv_card)

        lbl_inv = QLabel("SERVO AXIS INVERSION")
        lbl_inv.setProperty("class", "section-title")
        inv_layout.addWidget(lbl_inv)

        self.chk_inv_pan = QCheckBox("Invert Pan Axis (Left / Right)")
        self.chk_inv_tilt = QCheckBox("Invert Tilt Axis (Up / Down)")
        inv_layout.addWidget(self.chk_inv_pan)
        inv_layout.addWidget(self.chk_inv_tilt)
        layout.addWidget(inv_card)

        # Joystick Mode Card
        joy_card = QFrame()
        joy_card.setProperty("class", "gcs-card")
        joy_layout = QVBoxLayout(joy_card)

        lbl_joy = QLabel("JOYSTICK RETURN BEHAVIOR")
        lbl_joy.setProperty("class", "section-title")
        joy_layout.addWidget(lbl_joy)

        self.rad_spring = QRadioButton("Spring-Return to Center (Proportional Rate Mode)")
        self.rad_hold = QRadioButton("Hold Deflection Position (Direct Angle Mode)")
        self.joy_group = QButtonGroup(self)
        self.joy_group.addButton(self.rad_spring)
        self.joy_group.addButton(self.rad_hold)
        joy_layout.addWidget(self.rad_spring)
        joy_layout.addWidget(self.rad_hold)
        layout.addWidget(joy_card)

        layout.addStretch()

    def _build_overlay_tab(self):
        layout = QVBoxLayout(self.tab_overlay)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        # Reticle Card
        ret_card = QFrame()
        ret_card.setProperty("class", "gcs-card")
        ret_layout = QVBoxLayout(ret_card)

        lbl = QLabel("DEFAULT RETICLE STYLE")
        lbl.setProperty("class", "section-title")
        ret_layout.addWidget(lbl)

        self.reticle_style_combo = QComboBox()
        self.reticle_style_combo.addItem("Tactical Circle & Mil-Dot", "tactical")
        self.reticle_style_combo.addItem("Classic Mil-Dot Cross", "mil_dot")
        self.reticle_style_combo.addItem("Framing Target Brackets", "brackets")
        self.reticle_style_combo.addItem("Minimal Simple Dot", "simple")
        ret_layout.addWidget(self.reticle_style_combo)
        layout.addWidget(ret_card)

        # Visibility Checkboxes Card
        vis_card = QFrame()
        vis_card.setProperty("class", "gcs-card")
        vis_layout = QGridLayout(vis_card)

        lbl_vis = QLabel("OVERLAY VISIBILITY TOGGLES")
        lbl_vis.setProperty("class", "section-title")
        vis_layout.addWidget(lbl_vis, 0, 0, 1, 2)

        self.chk_show_crosshair = QCheckBox("Crosshairs")
        self.chk_show_timestamp = QCheckBox("Timestamp & MET")
        self.chk_show_fps = QCheckBox("FPS & Resolution")
        self.chk_show_system = QCheckBox("CPU / Temp / RAM")
        self.chk_show_coords = QCheckBox("GPS Coordinates")
        self.chk_show_horizon = QCheckBox("Artificial Horizon")
        self.chk_show_gimbal = QCheckBox("Gimbal Azimuth Tape")
        self.chk_show_grid = QCheckBox("Rule-of-Thirds Grid")

        vis_layout.addWidget(self.chk_show_crosshair, 1, 0)
        vis_layout.addWidget(self.chk_show_timestamp, 1, 1)
        vis_layout.addWidget(self.chk_show_fps, 2, 0)
        vis_layout.addWidget(self.chk_show_system, 2, 1)
        vis_layout.addWidget(self.chk_show_coords, 3, 0)
        vis_layout.addWidget(self.chk_show_horizon, 3, 1)
        vis_layout.addWidget(self.chk_show_gimbal, 4, 0)
        vis_layout.addWidget(self.chk_show_grid, 4, 1)

        layout.addWidget(vis_card)
        layout.addStretch()

    def _build_recording_tab(self):
        layout = QVBoxLayout(self.tab_recording)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        rec_card = QFrame()
        rec_card.setProperty("class", "gcs-card")
        rec_layout = QVBoxLayout(rec_card)

        lbl = QLabel("CAPTURES & RECORDING DESTINATION")
        lbl.setProperty("class", "section-title")
        rec_layout.addWidget(lbl)

        row_dir = QHBoxLayout()
        self.rec_dir_input = QLineEdit()
        btn_browse = QPushButton("BROWSE...")
        btn_browse.clicked.connect(self._browse_rec_dir)
        row_dir.addWidget(self.rec_dir_input, 2)
        row_dir.addWidget(btn_browse)
        rec_layout.addLayout(row_dir)

        row_codec = QHBoxLayout()
        row_codec.addWidget(QLabel("VIDEO CODEC:"))
        self.codec_combo = QComboBox()
        self.codec_combo.addItem("MP4 (MPEG-4 Part 2 / mp4v)", "mp4v")
        self.codec_combo.addItem("AVI (XVID High Compatibility)", "XVID")
        self.codec_combo.addItem("AVI (Motion-JPEG)", "MJPG")
        row_codec.addWidget(self.codec_combo, 2)
        rec_layout.addLayout(row_codec)

        row_fps = QHBoxLayout()
        row_fps.addWidget(QLabel("TARGET FPS:"))
        self.fps_spin = QSpinBox()
        self.fps_spin.setRange(10, 60)
        self.fps_spin.setValue(30)
        row_fps.addWidget(self.fps_spin, 2)
        rec_layout.addLayout(row_fps)

        layout.addWidget(rec_card)
        layout.addStretch()

    def _browse_rec_dir(self):
        dir_path = QFileDialog.getExistingDirectory(self, "Select Recordings Directory", self.rec_dir_input.text())
        if dir_path:
            self.rec_dir_input.setText(dir_path)

    def load_from_config(self):
        # Appearance
        theme_idx = self.theme_combo.findData(config.get("theme", "dark"))
        if theme_idx >= 0:
            self.theme_combo.setCurrentIndex(theme_idx)
        self.chk_sound.setChecked(config.get("sound_effects", True))

        # Network
        self.ip_input.setText(config.get("air_unit_ip", "127.0.0.1"))
        self.port_input.setValue(config.get("air_unit_port", 5000))
        stream_idx = self.stream_endpoint_combo.findData(config.get("stream_endpoint", "/video_feed"))
        if stream_idx >= 0:
            self.stream_endpoint_combo.setCurrentIndex(stream_idx)
        rate_idx = self.telemetry_rate_combo.findData(config.get("telemetry_rate_ms", 500))
        if rate_idx >= 0:
            self.telemetry_rate_combo.setCurrentIndex(rate_idx)

        # Gimbal
        self.slew_slider.setValue(int(config.get("slew_speed", 45)))
        self.chk_inv_pan.setChecked(config.get("invert_pan", False))
        self.chk_inv_tilt.setChecked(config.get("invert_tilt", False))
        if config.get("joystick_mode", "spring") == "spring":
            self.rad_spring.setChecked(True)
        else:
            self.rad_hold.setChecked(True)

        # Overlay
        ret_idx = self.reticle_style_combo.findData(config.get("crosshair_style", "tactical"))
        if ret_idx >= 0:
            self.reticle_style_combo.setCurrentIndex(ret_idx)
        self.chk_show_crosshair.setChecked(config.get("show_crosshair", True))
        self.chk_show_timestamp.setChecked(config.get("show_timestamp", True))
        self.chk_show_fps.setChecked(config.get("show_fps", True))
        self.chk_show_system.setChecked(config.get("show_system_health", True))
        self.chk_show_coords.setChecked(config.get("show_coordinates", True))
        self.chk_show_horizon.setChecked(config.get("show_horizon", True))
        self.chk_show_gimbal.setChecked(config.get("show_gimbal_angles", True))
        self.chk_show_grid.setChecked(config.get("show_grid", False))

        # Recording
        self.rec_dir_input.setText(config.get("recordings_dir", ""))
        codec_idx = self.codec_combo.findData(config.get("recording_codec", "mp4v"))
        if codec_idx >= 0:
            self.codec_combo.setCurrentIndex(codec_idx)
        self.fps_spin.setValue(config.get("recording_fps", 30))

    def _on_theme_preview(self, idx: int):
        theme_key = self.theme_combo.itemData(idx)
        p = theme_manager.THEMES.get(theme_key)
        if p:
            self.theme_desc_lbl.setText(p.description)

    def _test_connection(self):
        ip = self.ip_input.text().strip()
        port = self.port_input.value()
        self.link_result_lbl.setText(f"Pinging Air Unit at http://{ip}:{port}...")
        self.link_result_lbl.setStyleSheet("color: #00d2ff;")

        success, msg, rtt = air_unit_client.test_connection(ip, port)
        if success:
            self.link_result_lbl.setText(f"✓ Link Verified! ({rtt} ms) - {msg}")
            self.link_result_lbl.setStyleSheet("color: #00e676; font-weight: bold;")
        else:
            self.link_result_lbl.setText(f"✗ Connection Failed: {msg}")
            self.link_result_lbl.setStyleSheet("color: #ff3d71; font-weight: bold;")

    def _save_and_apply(self):
        theme_key = self.theme_combo.currentData()
        
        updated = {
            "theme": theme_key,
            "sound_effects": self.chk_sound.isChecked(),
            "air_unit_ip": self.ip_input.text().strip(),
            "air_unit_port": self.port_input.value(),
            "stream_endpoint": self.stream_endpoint_combo.currentData(),
            "telemetry_rate_ms": self.telemetry_rate_combo.currentData(),
            "slew_speed": float(self.slew_slider.value()),
            "invert_pan": self.chk_inv_pan.isChecked(),
            "invert_tilt": self.chk_inv_tilt.isChecked(),
            "joystick_mode": "spring" if self.rad_spring.isChecked() else "hold",
            "crosshair_style": self.reticle_style_combo.currentData(),
            "show_crosshair": self.chk_show_crosshair.isChecked(),
            "show_timestamp": self.chk_show_timestamp.isChecked(),
            "show_fps": self.chk_show_fps.isChecked(),
            "show_system_health": self.chk_show_system.isChecked(),
            "show_coordinates": self.chk_show_coords.isChecked(),
            "show_horizon": self.chk_show_horizon.isChecked(),
            "show_gimbal_angles": self.chk_show_gimbal.isChecked(),
            "show_grid": self.chk_show_grid.isChecked(),
            "recordings_dir": self.rec_dir_input.text().strip(),
            "recording_codec": self.codec_combo.currentData(),
            "recording_fps": self.fps_spin.value()
        }

        config.update(updated)
        theme_manager.set_theme(theme_key)

        # Sync overlay and slew speed with Air Unit
        air_unit_client.set_slew_speed(updated["slew_speed"])
        air_unit_client.sync_overlay_config({
            "show_crosshair": updated["show_crosshair"],
            "crosshair_style": updated["crosshair_style"],
            "show_timestamp": updated["show_timestamp"],
            "show_fps": updated["show_fps"],
            "show_system_health": updated["show_system_health"],
            "show_coordinates": updated["show_coordinates"],
            "show_horizon": updated["show_horizon"],
            "show_gimbal_angles": updated["show_gimbal_angles"],
            "show_grid": updated["show_grid"]
        })

        self.settings_saved.emit(updated)
        self.accept()

    def _reset_defaults(self):
        reply = QMessageBox.question(
            self, "Restore Defaults", 
            "Restore all configuration settings to default values?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            config.reset_defaults()
            self.load_from_config()
            theme_manager.set_theme(config.get("theme", "dark"))
