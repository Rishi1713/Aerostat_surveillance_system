"""
Aerostat GCS - Gimbal & Payload Control Right Panel
Houses 2D virtual trackpad, directional step D-pad, direct angle sliders,
tactical look presets, and keyboard hotkeys cheat card.
"""
from PyQt5.QtWidgets import (
    QWidget, QFrame, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, 
    QPushButton, QSlider, QSpinBox, QScrollArea
)
from PyQt5.QtCore import Qt, pyqtSignal

from .joystick_widget import JoystickWidget
from ..theme_manager import theme_manager
from ..network_client import air_unit_client
from ..config import config

class GimbalPanel(QFrame):
    gimbal_command_sent = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("gimbal-panel")
        self.setProperty("class", "gcs-panel")
        self.setFixedWidth(290)

        self.step_size = config.get("step_size", 5.0)
        self.current_pan = 0.0
        self.current_tilt = 0.0
        self.target_pan = 0.0
        self.target_tilt = 0.0

        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(8)

        # Panel Header
        header_layout = QHBoxLayout()
        icon_lbl = QLabel("◎")
        icon_lbl.setStyleSheet("color: #00d2ff; font-weight: bold;")
        title_lbl = QLabel("GIMBAL PAYLOAD CONTROL")
        title_lbl.setProperty("class", "panel-title")
        self.backend_tag = QLabel("PWM SERVO")
        self.backend_tag.setStyleSheet("background: rgba(0,210,255,0.12); color: #00d2ff; padding: 2px 6px; border-radius: 3px; font-weight: bold; font-size: 9px;")

        header_layout.addWidget(icon_lbl)
        header_layout.addWidget(title_lbl)
        header_layout.addStretch()
        header_layout.addWidget(self.backend_tag)
        main_layout.addLayout(header_layout)

        # Scroll container
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        scroll_content = QWidget()
        content_layout = QVBoxLayout(scroll_content)
        content_layout.setContentsMargins(0, 0, 4, 0)
        content_layout.setSpacing(8)

        # --- 1. 2D JOYSTICK CARD ---
        joy_card = self._create_card("2D JOYSTICK TRACKPAD")
        joy_layout = QVBoxLayout(joy_card)
        joy_layout.setSpacing(6)

        # Sensitivity & Mode row
        mode_row = QHBoxLayout()
        sens_lbl = QLabel("SENSITIVITY:")
        sens_lbl.setProperty("class", "metric-label")
        mode_row.addWidget(sens_lbl)

        self.btn_sens_half = QPushButton("0.5x")
        self.btn_sens_one = QPushButton("1.0x")
        self.btn_sens_two = QPushButton("2.0x")
        for btn, val in [(self.btn_sens_half, 0.5), (self.btn_sens_one, 1.0), (self.btn_sens_two, 2.0)]:
            btn.setProperty("class", "btn-step")
            btn.clicked.connect(lambda _, v=val, b=btn: self._set_sensitivity(v, b))
            mode_row.addWidget(btn)
        self.btn_sens_one.setProperty("class", "btn-primary")

        joy_layout.addLayout(mode_row)

        self.joystick_widget = JoystickWidget()
        self.joystick_widget.joystick_moved.connect(self._on_joystick_moved)
        joy_layout.addWidget(self.joystick_widget)

        # Current Angles Readout Deck
        angles_layout = QHBoxLayout()
        
        # Pan Box
        pan_box = QFrame()
        pan_box.setProperty("class", "gcs-card")
        pb_layout = QVBoxLayout(pan_box)
        pb_layout.setContentsMargins(4, 4, 4, 4)
        pb_layout.setSpacing(2)
        pb_title = QLabel("PAN (AZIMUTH)")
        pb_title.setProperty("class", "metric-label")
        self.pan_val_lbl = QLabel("0.0°")
        self.pan_val_lbl.setProperty("class", "metric-value")
        self.pan_tgt_lbl = QLabel("TGT: 0.0°")
        self.pan_tgt_lbl.setProperty("class", "metric-label")
        self.pan_tgt_lbl.setStyleSheet("font-size: 8px;")
        pb_layout.addWidget(pb_title, alignment=Qt.AlignCenter)
        pb_layout.addWidget(self.pan_val_lbl, alignment=Qt.AlignCenter)
        pb_layout.addWidget(self.pan_tgt_lbl, alignment=Qt.AlignCenter)

        # Tilt Box
        tilt_box = QFrame()
        tilt_box.setProperty("class", "gcs-card")
        tb_layout = QVBoxLayout(tilt_box)
        tb_layout.setContentsMargins(4, 4, 4, 4)
        tb_layout.setSpacing(2)
        tb_title = QLabel("TILT (ELEVATION)")
        tb_title.setProperty("class", "metric-label")
        self.tilt_val_lbl = QLabel("0.0°")
        self.tilt_val_lbl.setProperty("class", "metric-value")
        self.tilt_val_lbl.setStyleSheet("color: #00e676;")
        self.tilt_tgt_lbl = QLabel("TGT: 0.0°")
        self.tilt_tgt_lbl.setProperty("class", "metric-label")
        self.tilt_tgt_lbl.setStyleSheet("font-size: 8px;")
        tb_layout.addWidget(tb_title, alignment=Qt.AlignCenter)
        tb_layout.addWidget(self.tilt_val_lbl, alignment=Qt.AlignCenter)
        tb_layout.addWidget(self.tilt_tgt_lbl, alignment=Qt.AlignCenter)

        angles_layout.addWidget(pan_box)
        angles_layout.addWidget(tilt_box)
        joy_layout.addLayout(angles_layout)

        content_layout.addWidget(joy_card)

        # --- 2. DIRECTIONAL STEP D-PAD CARD ---
        dpad_card = self._create_card("DIRECTIONAL STEP NUDGE")
        dpad_layout = QVBoxLayout(dpad_card)
        dpad_layout.setSpacing(6)

        step_row = QHBoxLayout()
        step_lbl = QLabel("STEP ANGLE:")
        step_lbl.setProperty("class", "metric-label")
        step_row.addWidget(step_lbl)

        self.step_buttons = []
        for s_val in [0.5, 1.0, 5.0, 15.0]:
            s_btn = QPushButton(f"{s_val}°")
            s_btn.setProperty("class", "btn-step")
            if s_val == self.step_size:
                s_btn.setProperty("class", "btn-primary")
            s_btn.clicked.connect(lambda _, v=s_val, b=s_btn: self._set_step_size(v, b))
            self.step_buttons.append(s_btn)
            step_row.addWidget(s_btn)
        dpad_layout.addLayout(step_row)

        # D-Pad Grid
        dpad_grid = QGridLayout()
        dpad_grid.setSpacing(4)

        btn_up = QPushButton("▲")
        btn_down = QPushButton("▼")
        btn_left = QPushButton("◀")
        btn_right = QPushButton("▶")
        btn_center = QPushButton("●")

        for b in [btn_up, btn_down, btn_left, btn_right, btn_center]:
            b.setFixedSize(42, 34)

        btn_center.setStyleSheet("color: #00e676; font-size: 14px;")

        btn_up.clicked.connect(lambda: self.nudge(0, -self.step_size))
        btn_down.clicked.connect(lambda: self.nudge(0, self.step_size))
        btn_left.clicked.connect(lambda: self.nudge(-self.step_size, 0))
        btn_right.clicked.connect(lambda: self.nudge(self.step_size, 0))
        btn_center.clicked.connect(self.center)

        dpad_grid.addWidget(btn_up, 0, 1)
        dpad_grid.addWidget(btn_left, 1, 0)
        dpad_grid.addWidget(btn_center, 1, 1)
        dpad_grid.addWidget(btn_right, 1, 2)
        dpad_grid.addWidget(btn_down, 2, 1)

        dpad_layout.addLayout(dpad_grid)
        content_layout.addWidget(dpad_card)

        # --- 3. DIRECT TARGET SLIDERS CARD ---
        direct_card = self._create_card("DIRECT ANGLE TARGETING")
        direct_layout = QVBoxLayout(direct_card)
        direct_layout.setSpacing(6)

        # Pan Slider & Spinbox
        pan_hdr = QHBoxLayout()
        pan_hdr.addWidget(QLabel("PAN TARGET:"), alignment=Qt.AlignLeft)
        self.pan_spin = QSpinBox()
        self.pan_spin.setRange(-90, 90)
        self.pan_spin.setValue(0)
        self.pan_spin.setSuffix("°")
        pan_hdr.addWidget(self.pan_spin, alignment=Qt.AlignRight)
        direct_layout.addLayout(pan_hdr)

        self.pan_slider = QSlider(Qt.Horizontal)
        self.pan_slider.setRange(-90, 90)
        self.pan_slider.setValue(0)
        self.pan_slider.valueChanged.connect(self.pan_spin.setValue)
        self.pan_spin.valueChanged.connect(self.pan_slider.setValue)
        self.pan_slider.sliderReleased.connect(self._on_direct_slider_released)
        direct_layout.addWidget(self.pan_slider)

        # Tilt Slider & Spinbox
        tilt_hdr = QHBoxLayout()
        tilt_hdr.addWidget(QLabel("TILT TARGET:"), alignment=Qt.AlignLeft)
        self.tilt_spin = QSpinBox()
        self.tilt_spin.setRange(-45, 45)
        self.tilt_spin.setValue(0)
        self.tilt_spin.setSuffix("°")
        tilt_hdr.addWidget(self.tilt_spin, alignment=Qt.AlignRight)
        direct_layout.addLayout(tilt_hdr)

        self.tilt_slider = QSlider(Qt.Horizontal)
        self.tilt_slider.setRange(-45, 45)
        self.tilt_slider.setValue(0)
        self.tilt_slider.valueChanged.connect(self.tilt_spin.setValue)
        self.tilt_spin.valueChanged.connect(self.tilt_slider.setValue)
        self.tilt_slider.sliderReleased.connect(self._on_direct_slider_released)
        direct_layout.addWidget(self.tilt_slider)

        content_layout.addWidget(direct_card)

        # --- 4. TACTICAL PRESETS CARD ---
        preset_card = self._create_card("QUICK LOOK PRESETS")
        preset_layout = QGridLayout(preset_card)
        preset_layout.setSpacing(4)

        presets = [
            ("0° CENTER", "center", 0, 0),
            ("NADIR (DOWN)", "down", 0, 1),
            ("HORIZON", "horizon", 1, 0),
            ("LEFT 45°", "left_45", 1, 1),
            ("RIGHT 45°", "right_45", 2, 0),
            ("180° REAR", "rear", 2, 1)
        ]

        for title, code, r, c in presets:
            btn = QPushButton(title)
            btn.setStyleSheet("font-size: 9px; padding: 4px;")
            btn.clicked.connect(lambda _, p=code: self.send_preset(p))
            preset_layout.addWidget(btn, r, c)

        content_layout.addWidget(preset_card)

        # --- 5. HOTKEYS CHEAT CARD ---
        hotkey_card = self._create_card("KEYBOARD HOTKEYS")
        hk_layout = QVBoxLayout(hotkey_card)
        hk_layout.setSpacing(3)

        keys = [
            ("W / S", "Tilt Up / Down"),
            ("A / D", "Pan Left / Right"),
            ("SPACE", "Center Gimbal"),
            ("P", "Toggle Patrol Sweep"),
            ("R", "Toggle Video Recording"),
            ("C", "Capture Snapshot"),
            ("T", "Cycle UI Theme")
        ]

        for k, desc in keys:
            row = QHBoxLayout()
            k_lbl = QLabel(k)
            k_lbl.setStyleSheet("background: rgba(0,210,255,0.15); color: #00d2ff; font-weight: bold; font-family: Consolas; padding: 1px 4px; border-radius: 2px; font-size: 8px;")
            d_lbl = QLabel(desc)
            d_lbl.setProperty("class", "metric-label")
            d_lbl.setStyleSheet("font-size: 9px;")
            row.addWidget(k_lbl)
            row.addWidget(d_lbl)
            row.addStretch()
            hk_layout.addLayout(row)

        content_layout.addWidget(hotkey_card)
        content_layout.addStretch()

        scroll.setWidget(scroll_content)
        main_layout.addWidget(scroll)

    def _create_card(self, title: str) -> QFrame:
        card = QFrame()
        card.setProperty("class", "gcs-card")
        layout = QVBoxLayout()
        layout.setContentsMargins(6, 6, 6, 6)
        lbl = QLabel(title)
        lbl.setProperty("class", "section-title")
        layout.addWidget(lbl)
        return card

    def _set_sensitivity(self, val: float, active_btn: QPushButton):
        for btn in [self.btn_sens_half, self.btn_sens_one, self.btn_sens_two]:
            btn.setProperty("class", "btn-step")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        active_btn.setProperty("class", "btn-primary")
        active_btn.style().unpolish(active_btn)
        active_btn.style().polish(active_btn)
        self.joystick_widget.set_sensitivity(val)

    def _set_step_size(self, val: float, active_btn: QPushButton):
        self.step_size = val
        for btn in self.step_buttons:
            btn.setProperty("class", "btn-step")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        active_btn.setProperty("class", "btn-primary")
        active_btn.style().unpolish(active_btn)
        active_btn.style().polish(active_btn)

    def _on_joystick_moved(self, norm_x: float, norm_y: float):
        if config.get("invert_pan", False):
            norm_x = -norm_x
        if config.get("invert_tilt", False):
            norm_y = -norm_y

        if config.get("joystick_mode", "spring") == "spring":
            # Proportional rate deflection
            pan_delta = norm_x * 4.0
            tilt_delta = norm_y * 3.0
            air_unit_client.send_gimbal_command(pan_delta, tilt_delta, relative=True)
        else:
            # Absolute position mode
            tgt_pan = norm_x * 90.0
            tgt_tilt = norm_y * 45.0
            air_unit_client.send_gimbal_command(tgt_pan, tgt_tilt, relative=False)

    def _on_direct_slider_released(self):
        pan = float(self.pan_slider.value())
        tilt = float(self.tilt_slider.value())
        air_unit_client.send_gimbal_command(pan, tilt, relative=False)

    def nudge(self, delta_pan: float, delta_tilt: float):
        if config.get("invert_pan", False):
            delta_pan = -delta_pan
        if config.get("invert_tilt", False):
            delta_tilt = -delta_tilt
        air_unit_client.send_gimbal_command(delta_pan, delta_tilt, relative=True)

    def center(self):
        self.joystick_widget.reset_to_center()
        self.pan_slider.setValue(0)
        self.tilt_slider.setValue(0)
        air_unit_client.center_gimbal()

    def send_preset(self, preset_name: str):
        air_unit_client.set_preset(preset_name)

    def sync_gimbal_state(self, gimbal_state: dict):
        if not gimbal_state:
            return
        self.current_pan = gimbal_state.get("pan", 0.0)
        self.current_tilt = gimbal_state.get("tilt", 0.0)
        tgt_pan = gimbal_state.get("target_pan", self.current_pan)
        tgt_tilt = gimbal_state.get("target_tilt", self.current_tilt)
        backend = gimbal_state.get("backend", "PWM SERVO")

        self.pan_val_lbl.setText(f"{self.current_pan:+.1f}°")
        self.tilt_val_lbl.setText(f"{self.current_tilt:+.1f}°")
        self.pan_tgt_lbl.setText(f"TGT: {tgt_pan:+.1f}°")
        self.tilt_tgt_lbl.setText(f"TGT: {tgt_tilt:+.1f}°")
        self.backend_tag.setText(backend)
