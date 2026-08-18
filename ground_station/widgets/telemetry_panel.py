"""
Aerostat GCS - Mission Telemetry & Flight Deck Left Panel
Displays real-time hardware health, attitude horizon, 360° compass rose, GPS geodata, and atmospherics.
"""
from PyQt5.QtWidgets import (
    QWidget, QFrame, QVBoxLayout, QHBoxLayout, QLabel, 
    QProgressBar, QPushButton, QScrollArea, QApplication
)
from PyQt5.QtCore import Qt, pyqtSignal

from .artificial_horizon import ArtificialHorizon
from .compass_widget import CompassWidget
from ..theme_manager import theme_manager

class TelemetryPanel(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("telemetry-panel")
        self.setProperty("class", "gcs-panel")
        self.setFixedWidth(270)

        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(8)

        # Panel Header
        header_layout = QHBoxLayout()
        icon_lbl = QLabel("▲")
        icon_lbl.setStyleSheet("color: #00d2ff; font-weight: bold;")
        title_lbl = QLabel("MISSION TELEMETRY")
        title_lbl.setProperty("class", "panel-title")
        live_tag = QLabel("LIVE")
        live_tag.setStyleSheet("background: rgba(0,230,118,0.15); color: #00e676; padding: 2px 6px; border-radius: 3px; font-weight: bold; font-size: 9px;")

        header_layout.addWidget(icon_lbl)
        header_layout.addWidget(title_lbl)
        header_layout.addStretch()
        header_layout.addWidget(live_tag)
        main_layout.addLayout(header_layout)

        # Scroll area for telemetry cards
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        scroll_content = QWidget()
        content_layout = QVBoxLayout(scroll_content)
        content_layout.setContentsMargins(0, 0, 4, 0)
        content_layout.setSpacing(8)

        # --- 1. HARDWARE HEALTH CARD ---
        hw_card = self._create_card("HARDWARE HEALTH")
        hw_layout = QVBoxLayout(hw_card)
        hw_layout.setSpacing(6)

        # CPU
        self.cpu_bar, self.cpu_val = self._create_metric_row(hw_layout, "CPU LOAD", "0.0%")
        # Temp
        self.temp_bar, self.temp_val = self._create_metric_row(hw_layout, "CORE TEMP", "0.0 °C", max_val=85)
        # RAM
        self.ram_bar, self.ram_val = self._create_metric_row(hw_layout, "RAM USAGE", "0.0%")

        content_layout.addWidget(hw_card)

        # --- 2. ATTITUDE / HORIZON CARD ---
        att_card = self._create_card("AEROSTAT ATTITUDE (PITCH / ROLL)")
        att_layout = QVBoxLayout(att_card)
        att_layout.setSpacing(4)

        self.horizon_widget = ArtificialHorizon()
        att_layout.addWidget(self.horizon_widget)
        content_layout.addWidget(att_card)

        # --- 3. COMPASS & AZIMUTH CARD ---
        comp_card = self._create_card("COMPASS & AZIMUTH BEARING")
        comp_layout = QVBoxLayout(comp_card)
        comp_layout.setSpacing(4)

        self.compass_widget = CompassWidget()
        comp_layout.addWidget(self.compass_widget)

        # Compass Readouts
        comp_readouts = QHBoxLayout()
        self.hdg_lbl = QLabel("HDG: 000°")
        self.hdg_lbl.setProperty("class", "metric-value")
        self.hdg_lbl.setStyleSheet("font-size: 11px;")
        
        self.brg_lbl = QLabel("BRG: 000°")
        self.brg_lbl.setProperty("class", "metric-value")
        self.brg_lbl.setStyleSheet("font-size: 11px; color: #00e676;")
        
        comp_readouts.addWidget(self.hdg_lbl)
        comp_readouts.addStretch()
        comp_readouts.addWidget(self.brg_lbl)
        comp_layout.addLayout(comp_readouts)

        content_layout.addWidget(comp_card)

        # --- 4. GEODATA & ATMOSPHERICS CARD ---
        geo_card = self._create_card("GEODATA & ATMOSPHERICS")
        geo_layout = QVBoxLayout(geo_card)
        geo_layout.setSpacing(6)

        self.lat_lbl = QLabel("LAT: 28.613939° N")
        self.lat_lbl.setProperty("class", "metric-label")
        self.lon_lbl = QLabel("LON: 77.209021° E")
        self.lon_lbl.setProperty("class", "metric-label")
        self.alt_lbl = QLabel("ALT: 150.0 m AMSL")
        self.alt_lbl.setProperty("class", "metric-value")
        self.alt_lbl.setStyleSheet("font-size: 11px; color: #00e676;")
        self.wind_lbl = QLabel("WIND: 6.5 kt / 42 kg")
        self.wind_lbl.setProperty("class", "metric-label")

        geo_layout.addWidget(self.lat_lbl)
        geo_layout.addWidget(self.lon_lbl)
        geo_layout.addWidget(self.alt_lbl)
        geo_layout.addWidget(self.wind_lbl)

        btn_copy_gps = QPushButton("COPY COORDINATES")
        btn_copy_gps.setFixedHeight(22)
        btn_copy_gps.setStyleSheet("font-size: 9px; padding: 2px;")
        btn_copy_gps.clicked.connect(self._copy_gps)
        geo_layout.addWidget(btn_copy_gps)

        content_layout.addWidget(geo_card)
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

    def _create_metric_row(self, parent_layout: QVBoxLayout, name: str, default_val: str, max_val: int = 100):
        row = QHBoxLayout()
        name_lbl = QLabel(name)
        name_lbl.setProperty("class", "metric-label")
        val_lbl = QLabel(default_val)
        val_lbl.setProperty("class", "metric-value")
        val_lbl.setStyleSheet("font-size: 10px;")
        row.addWidget(name_lbl)
        row.addStretch()
        row.addWidget(val_lbl)

        bar = QProgressBar()
        bar.setRange(0, max_val)
        bar.setValue(0)
        bar.setFixedHeight(6)
        bar.setTextVisible(False)

        parent_layout.addLayout(row)
        parent_layout.addWidget(bar)
        return bar, val_lbl

    def update_telemetry(self, data: dict):
        """Processes live telemetry payload from Air Unit."""
        sys_data = data.get("system", {})
        flight = data.get("flight", {})
        gimbal = data.get("gimbal", {})

        # 1. Hardware health
        cpu = sys_data.get("cpu_percent", 0.0)
        temp = sys_data.get("cpu_temp_c", 0.0)
        ram = sys_data.get("ram_percent", 0.0)

        self.cpu_bar.setValue(int(cpu))
        self.cpu_val.setText(f"{cpu:.1f}%")
        self.temp_bar.setValue(int(temp))
        self.temp_val.setText(f"{temp:.1f} °C")
        self.ram_bar.setValue(int(ram))
        self.ram_val.setText(f"{ram:.1f}%")

        # 2. Attitude Horizon
        pitch = flight.get("pitch_deg", 0.0)
        roll = flight.get("roll_deg", 0.0)
        self.horizon_widget.set_attitude(pitch, roll)

        # 3. Compass
        hdg = flight.get("heading_deg", 0.0)
        brg = flight.get("effective_bearing", hdg)
        self.compass_widget.set_heading_and_bearing(hdg, brg)
        self.hdg_lbl.setText(f"HDG: {int(hdg):03d}°")
        self.brg_lbl.setText(f"BRG: {int(brg):03d}°")

        # 4. Geodata & Atmospherics
        lat = flight.get("latitude", 28.613939)
        lon = flight.get("longitude", 77.209021)
        alt = flight.get("altitude_m", 150.0)
        wind = flight.get("wind_speed_kts", 6.5)
        tension = flight.get("tether_tension_kg", 42.0)

        lat_dir = "N" if lat >= 0 else "S"
        lon_dir = "E" if lon >= 0 else "W"
        self.lat_lbl.setText(f"LAT: {abs(lat):.6f}° {lat_dir}")
        self.lon_lbl.setText(f"LON: {abs(lon):.6f}° {lon_dir}")
        self.alt_lbl.setText(f"ALT: {alt:.1f} m AMSL")
        self.wind_lbl.setText(f"WIND: {wind:.1f} kt / {tension:.0f} kg")

    def _copy_gps(self):
        lat_text = self.lat_lbl.text().replace("LAT: ", "")
        lon_text = self.lon_lbl.text().replace("LON: ", "")
        coords = f"{lat_text}, {lon_text}"
        QApplication.clipboard().setText(coords)
