"""
Aerostat GCS - Tactical Action Dock (Bottom Control Bar)
Hosts primary mission action triggers: Snapshot, Local Recording, Re-center, Auto-Patrol,
Palette Filter switching, Reticle selection, Digital Zoom, and Fullscreen.
"""
from PyQt5.QtWidgets import (
    QFrame, QHBoxLayout, QPushButton, QComboBox, QLabel
)
from PyQt5.QtCore import Qt, pyqtSignal

from ..theme_manager import theme_manager

class ActionDock(QFrame):
    snapshot_requested = pyqtSignal()
    record_toggled = pyqtSignal(bool)
    center_requested = pyqtSignal()
    patrol_toggled = pyqtSignal(bool)
    palette_changed = pyqtSignal(str)
    reticle_changed = pyqtSignal(str)
    zoom_step_requested = pyqtSignal(float)
    fullscreen_toggled = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("action-dock")
        self.setProperty("class", "gcs-card")
        self.setFixedHeight(44)
        
        self.is_recording = False
        self.is_patrolling = False

        self.init_ui()

    def init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(8)

        # Snapshot Button
        self.btn_snap = QPushButton("📷 SNAPSHOT")
        self.btn_snap.setToolTip("Capture High-Resolution Still Frame (Hotkey: C)")
        self.btn_snap.clicked.connect(self.snapshot_requested.emit)
        layout.addWidget(self.btn_snap)

        # Record Button
        self.btn_record = QPushButton("⏺ START RECORD")
        self.btn_record.setToolTip("Record Live Surveillance Stream Locally (Hotkey: R)")
        self.btn_record.setProperty("class", "btn-danger")
        self.btn_record.clicked.connect(self._toggle_record)
        layout.addWidget(self.btn_record)

        # Center Gimbal Button
        self.btn_center = QPushButton("🎯 CENTER GIMBAL")
        self.btn_center.setToolTip("Emergency Gimbal Recenter (Hotkey: Spacebar)")
        self.btn_center.clicked.connect(self.center_requested.emit)
        layout.addWidget(self.btn_center)

        # Auto Patrol Sweep Button
        self.btn_patrol = QPushButton("🔄 PATROL SCAN")
        self.btn_patrol.setToolTip("Autonomous Panoramic Sweep (Hotkey: P)")
        self.btn_patrol.clicked.connect(self._toggle_patrol)
        layout.addWidget(self.btn_patrol)

        layout.addStretch()

        # Palette Selector
        pal_lbl = QLabel("PALETTE:")
        pal_lbl.setProperty("class", "metric-label")
        layout.addWidget(pal_lbl)

        self.palette_combo = QComboBox()
        self.palette_combo.addItems([
            "Normal (Daylight)",
            "FLIR White-Hot",
            "FLIR Black-Hot",
            "Ironbow Thermal",
            "Tactical NVG Green"
        ])
        self.palette_combo.currentIndexChanged.connect(self._on_palette_changed)
        layout.addWidget(self.palette_combo)

        # Reticle Selector
        ret_lbl = QLabel("RETICLE:")
        ret_lbl.setProperty("class", "metric-label")
        layout.addWidget(ret_lbl)

        self.reticle_combo = QComboBox()
        self.reticle_combo.addItems([
            "Tactical Mil-Dot",
            "Mil-Dot Cross",
            "Target Brackets",
            "Simple Dot",
            "Reticle Off"
        ])
        self.reticle_combo.currentIndexChanged.connect(self._on_reticle_changed)
        layout.addWidget(self.reticle_combo)

        # Zoom buttons
        btn_zoom_out = QPushButton("-")
        btn_zoom_out.setFixedWidth(24)
        btn_zoom_out.clicked.connect(lambda: self.zoom_step_requested.emit(-0.25))
        
        self.zoom_lbl = QLabel("1.0x")
        self.zoom_lbl.setProperty("class", "metric-value")
        self.zoom_lbl.setStyleSheet("font-size: 10px; padding: 0 4px;")

        btn_zoom_in = QPushButton("+")
        btn_zoom_in.setFixedWidth(24)
        btn_zoom_in.clicked.connect(lambda: self.zoom_step_requested.emit(0.25))

        layout.addWidget(btn_zoom_out)
        layout.addWidget(self.zoom_lbl)
        layout.addWidget(btn_zoom_in)

        # Fullscreen Button
        btn_fs = QPushButton("⛶")
        btn_fs.setToolTip("Toggle Fullscreen Viewport (Hotkey: F11)")
        btn_fs.setFixedWidth(28)
        btn_fs.clicked.connect(self.fullscreen_toggled.emit)
        layout.addWidget(btn_fs)

    def _toggle_record(self):
        self.is_recording = not self.is_recording
        if self.is_recording:
            self.btn_record.setText("⏹ STOP RECORD")
            self.btn_record.setStyleSheet("background-color: #ff1744; color: #ffffff; font-weight: bold;")
        else:
            self.btn_record.setText("⏺ START RECORD")
            self.btn_record.setStyleSheet("")
            self.btn_record.setProperty("class", "btn-danger")
        self.record_toggled.emit(self.is_recording)

    def _toggle_patrol(self):
        self.is_patrolling = not self.is_patrolling
        if self.is_patrolling:
            self.btn_patrol.setText("🔄 PATROL: ACTIVE")
            self.btn_patrol.setProperty("class", "btn-primary")
        else:
            self.btn_patrol.setText("🔄 PATROL SCAN")
            self.btn_patrol.setProperty("class", "")
        self.btn_patrol.style().unpolish(self.btn_patrol)
        self.btn_patrol.style().polish(self.btn_patrol)
        self.patrol_toggled.emit(self.is_patrolling)

    def _on_palette_changed(self, idx: int):
        palettes = ["normal", "white_hot", "black_hot", "ironbow", "nvg"]
        if 0 <= idx < len(palettes):
            self.palette_changed.emit(palettes[idx])

    def _on_reticle_changed(self, idx: int):
        reticles = ["tactical", "mil_dot", "brackets", "simple", "off"]
        if 0 <= idx < len(reticles):
            self.reticle_changed.emit(reticles[idx])

    def set_zoom_display(self, zoom: float):
        self.zoom_lbl.setText(f"{zoom:.1f}x")
