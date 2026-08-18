"""
Aerostat GCS - Theme & Styling Engine
Provides professional aerospace / defense Command & Control (C2) design systems,
supporting multiple curated themes including Dark Mode, Light Mode, NVG Green, Thermal Amber, and Cyber Cobalt.
"""
from dataclasses import dataclass
from PyQt5.QtGui import QColor, QFont
from PyQt5.QtCore import QObject, pyqtSignal

@dataclass
class ThemePalette:
    name: str
    display_name: str
    description: str
    bg_base: str
    bg_panel: str
    bg_card: str
    bg_hover: str
    bg_input: str
    border_dim: str
    border_focus: str
    accent_primary: str
    accent_secondary: str
    accent_warning: str
    accent_danger: str
    text_primary: str
    text_muted: str
    text_dim: str
    
    # QPainter specialized colors
    horizon_sky: QColor
    horizon_ground: QColor
    horizon_line: QColor
    horizon_pitch: QColor
    aircraft_symbol: QColor
    compass_dial: QColor
    compass_needle: QColor
    compass_bearing: QColor
    joystick_bg: QColor
    joystick_grid: QColor
    joystick_puck: QColor

class ThemeManager(QObject):
    theme_changed = pyqtSignal(str)

    THEMES = {
        "dark": ThemePalette(
            name="dark",
            display_name="Dark Ops (Default)",
            description="High-contrast aerospace stealth theme for command centers.",
            bg_base="#0b0f17",
            bg_panel="#121824",
            bg_card="#182030",
            bg_hover="#222c42",
            bg_input="#0d131e",
            border_dim="#1f293d",
            border_focus="#00d2ff",
            accent_primary="#00d2ff",
            accent_secondary="#00e676",
            accent_warning="#ffab00",
            accent_danger="#ff3d71",
            text_primary="#f8fafc",
            text_muted="#94a3b8",
            text_dim="#64748b",
            horizon_sky=QColor(14, 34, 61, 230),
            horizon_ground=QColor(22, 38, 26, 230),
            horizon_line=QColor(0, 210, 255),
            horizon_pitch=QColor(0, 210, 255, 200),
            aircraft_symbol=QColor(0, 230, 118),
            compass_dial=QColor(14, 21, 33),
            compass_needle=QColor(255, 61, 113),
            compass_bearing=QColor(0, 210, 255),
            joystick_bg=QColor(11, 16, 26),
            joystick_grid=QColor(0, 210, 255, 45),
            joystick_puck=QColor(0, 210, 255)
        ),
        "light": ThemePalette(
            name="light",
            display_name="Field Daylight (Light Mode)",
            description="Crisp high-visibility sunlight theme for field tablets and outdoors.",
            bg_base="#f1f5f9",
            bg_panel="#ffffff",
            bg_card="#f8fafc",
            bg_hover="#e2e8f0",
            bg_input="#ffffff",
            border_dim="#cbd5e1",
            border_focus="#0284c7",
            accent_primary="#0284c7",
            accent_secondary="#16a34a",
            accent_warning="#d97706",
            accent_danger="#dc2626",
            text_primary="#0f172a",
            text_muted="#475569",
            text_dim="#94a3b8",
            horizon_sky=QColor(186, 215, 245, 240),
            horizon_ground=QColor(194, 214, 186, 240),
            horizon_line=QColor(2, 132, 199),
            horizon_pitch=QColor(2, 132, 199, 220),
            aircraft_symbol=QColor(22, 163, 74),
            compass_dial=QColor(241, 245, 249),
            compass_needle=QColor(220, 38, 38),
            compass_bearing=QColor(2, 132, 199),
            joystick_bg=QColor(248, 250, 252),
            joystick_grid=QColor(2, 132, 199, 60),
            joystick_puck=QColor(2, 132, 199)
        ),
        "nvg": ThemePalette(
            name="nvg",
            display_name="Tactical NVG Green",
            description="Monochromatic phosphor night-vision theme preserving dark adaptation.",
            bg_base="#030d06",
            bg_panel="#06180a",
            bg_card="#092410",
            bg_hover="#0f3b1a",
            bg_input="#041208",
            border_dim="#124a20",
            border_focus="#00ff66",
            accent_primary="#00ff66",
            accent_secondary="#55ff99",
            accent_warning="#aaff00",
            accent_danger="#ff3300",
            text_primary="#e6ffed",
            text_muted="#66cc80",
            text_dim="#338048",
            horizon_sky=QColor(6, 26, 12, 240),
            horizon_ground=QColor(3, 14, 6, 240),
            horizon_line=QColor(0, 255, 102),
            horizon_pitch=QColor(0, 255, 102, 200),
            aircraft_symbol=QColor(85, 255, 153),
            compass_dial=QColor(4, 18, 8),
            compass_needle=QColor(0, 255, 102),
            compass_bearing=QColor(85, 255, 153),
            joystick_bg=QColor(4, 16, 7),
            joystick_grid=QColor(0, 255, 102, 50),
            joystick_puck=QColor(0, 255, 102)
        ),
        "thermal": ThemePalette(
            name="thermal",
            display_name="Sentinel Amber (FLIR)",
            description="High-contrast monochrome amber thermal aesthetic for optical analysis.",
            bg_base="#0f0a04",
            bg_panel="#171007",
            bg_card="#22180a",
            bg_hover="#33240f",
            bg_input="#120c05",
            border_dim="#3d2c14",
            border_focus="#ff9900",
            accent_primary="#ff9900",
            accent_secondary="#ffbb33",
            accent_warning="#ff6600",
            accent_danger="#ff2200",
            text_primary="#fff6eb",
            text_muted="#cca066",
            text_dim="#805d33",
            horizon_sky=QColor(28, 18, 8, 240),
            horizon_ground=QColor(15, 10, 4, 240),
            horizon_line=QColor(255, 153, 0),
            horizon_pitch=QColor(255, 153, 0, 200),
            aircraft_symbol=QColor(255, 187, 51),
            compass_dial=QColor(18, 12, 5),
            compass_needle=QColor(255, 34, 0),
            compass_bearing=QColor(255, 153, 0),
            joystick_bg=QColor(16, 11, 5),
            joystick_grid=QColor(255, 153, 0, 50),
            joystick_puck=QColor(255, 153, 0)
        ),
        "cyber": ThemePalette(
            name="cyber",
            display_name="Cyber Cobalt (Deep Navy)",
            description="Deep ocean cobalt navy with electric aqua telemetry.",
            bg_base="#050c18",
            bg_panel="#0a162b",
            bg_card="#0f203d",
            bg_hover="#162e57",
            bg_input="#071122",
            border_dim="#1a3560",
            border_focus="#00e5ff",
            accent_primary="#00e5ff",
            accent_secondary="#00e676",
            accent_warning="#ffb300",
            accent_danger="#ff1744",
            text_primary="#f0f9ff",
            text_muted="#7dd3fc",
            text_dim="#0284c7",
            horizon_sky=QColor(8, 26, 54, 240),
            horizon_ground=QColor(6, 38, 32, 240),
            horizon_line=QColor(0, 229, 255),
            horizon_pitch=QColor(0, 229, 255, 200),
            aircraft_symbol=QColor(0, 230, 118),
            compass_dial=QColor(9, 22, 43),
            compass_needle=QColor(255, 23, 68),
            compass_bearing=QColor(0, 229, 255),
            joystick_bg=QColor(7, 18, 36),
            joystick_grid=QColor(0, 229, 255, 50),
            joystick_puck=QColor(0, 229, 255)
        )
    }

    def __init__(self, initial_theme: str = "dark"):
        super().__init__()
        self.current_theme_name = initial_theme if initial_theme in self.THEMES else "dark"

    @property
    def current(self) -> ThemePalette:
        return self.THEMES[self.current_theme_name]

    def set_theme(self, theme_name: str):
        if theme_name in self.THEMES and theme_name != self.current_theme_name:
            self.current_theme_name = theme_name
            self.theme_changed.emit(theme_name)

    def toggle_dark_light(self):
        """Quick toggle between Dark Ops and Field Daylight."""
        if self.current_theme_name == "light":
            self.set_theme("dark")
        else:
            self.set_theme("light")

    def cycle_theme(self):
        """Cycle through all available themes."""
        theme_keys = list(self.THEMES.keys())
        idx = theme_keys.index(self.current_theme_name)
        next_idx = (idx + 1) % len(theme_keys)
        self.set_theme(theme_keys[next_idx])

    def get_stylesheet(self) -> str:
        """Generates comprehensive, polished Qt Style Sheet (QSS) for the active theme."""
        p = self.current
        return f"""
        /* ====================================================================
           AEROSTAT GCS - {p.display_name.upper()} QSS DESIGN SYSTEM
           ==================================================================== */
        
        QWidget {{
            background-color: {p.bg_base};
            color: {p.text_primary};
            font-family: 'Segoe UI', 'Outfit', 'Inter', -apple-system, sans-serif;
            font-size: 11px;
            selection-background-color: {p.accent_primary};
            selection-color: {p.bg_base};
        }}

        QMainWindow, QDialog {{
            background-color: {p.bg_base};
        }}

        /* Panels & Cards */
        QFrame.gcs-panel {{
            background-color: {p.bg_panel};
            border: 1px solid {p.border_dim};
            border-radius: 6px;
        }}

        QFrame.gcs-card {{
            background-color: {p.bg_card};
            border: 1px solid {p.border_dim};
            border-radius: 5px;
            padding: 4px;
        }}

        QFrame.gcs-card:hover {{
            border-color: {p.border_focus};
        }}

        /* Header Bar */
        QFrame#header-bar {{
            background-color: {p.bg_panel};
            border-bottom: 1px solid {p.border_dim};
            padding: 4px 12px;
        }}

        /* Section Headers */
        QLabel.section-title {{
            font-weight: 700;
            font-size: 10px;
            letter-spacing: 1px;
            color: {p.text_muted};
            text-transform: uppercase;
            padding-bottom: 2px;
        }}

        QLabel.panel-title {{
            font-weight: 800;
            font-size: 12px;
            letter-spacing: 1.2px;
            color: {p.text_primary};
        }}

        /* Readout Labels */
        QLabel.metric-value {{
            font-family: 'Consolas', 'JetBrains Mono', monospace;
            font-size: 13px;
            font-weight: 700;
            color: {p.accent_primary};
        }}

        QLabel.metric-label {{
            font-size: 9px;
            font-weight: 600;
            color: {p.text_muted};
            letter-spacing: 0.5px;
        }}

        /* Push Buttons */
        QPushButton {{
            background-color: {p.bg_card};
            color: {p.text_primary};
            border: 1px solid {p.border_dim};
            border-radius: 4px;
            padding: 5px 12px;
            font-weight: 600;
            font-size: 11px;
        }}

        QPushButton:hover {{
            background-color: {p.bg_hover};
            border-color: {p.accent_primary};
            color: {p.accent_primary};
        }}

        QPushButton:pressed {{
            background-color: {p.accent_primary};
            color: {p.bg_base};
        }}

        QPushButton:disabled {{
            background-color: {p.bg_input};
            color: {p.text_dim};
            border-color: {p.border_dim};
        }}

        QPushButton.btn-primary {{
            background-color: {p.accent_primary};
            color: {p.bg_base};
            border: 1px solid {p.accent_primary};
            font-weight: 700;
        }}

        QPushButton.btn-primary:hover {{
            background-color: {p.accent_secondary};
            border-color: {p.accent_secondary};
        }}

        QPushButton.btn-danger {{
            background-color: {p.accent_danger};
            color: #ffffff;
            border: 1px solid {p.accent_danger};
            font-weight: 700;
        }}

        QPushButton.btn-danger:hover {{
            background-color: #ff5588;
        }}

        QPushButton.btn-active {{
            background-color: {p.accent_primary};
            color: {p.bg_base};
            font-weight: 700;
            border-color: {p.accent_primary};
        }}

        QPushButton.btn-step {{
            padding: 2px 6px;
            font-family: 'Consolas', 'JetBrains Mono', monospace;
            font-size: 9px;
            min-width: 28px;
        }}

        /* Inputs & SpinBoxes */
        QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
            background-color: {p.bg_input};
            color: {p.text_primary};
            border: 1px solid {p.border_dim};
            border-radius: 4px;
            padding: 4px 8px;
            font-family: 'Consolas', 'JetBrains Mono', monospace;
            font-size: 11px;
        }}

        QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{
            border-color: {p.accent_primary};
        }}

        QComboBox::drop-down {{
            border: none;
            width: 20px;
        }}

        QComboBox QAbstractItemView {{
            background-color: {p.bg_panel};
            border: 1px solid {p.border_dim};
            selection-background-color: {p.accent_primary};
            selection-color: {p.bg_base};
        }}

        /* Sliders */
        QSlider::groove:horizontal {{
            height: 4px;
            background: {p.border_dim};
            border-radius: 2px;
        }}

        QSlider::sub-page:horizontal {{
            background: {p.accent_primary};
            border-radius: 2px;
        }}

        QSlider::handle:horizontal {{
            background: {p.accent_primary};
            border: 2px solid {p.bg_base};
            width: 14px;
            margin-top: -5px;
            margin-bottom: -5px;
            border-radius: 7px;
        }}

        QSlider::handle:horizontal:hover {{
            background: {p.accent_secondary};
            width: 16px;
            margin-top: -6px;
            margin-bottom: -6px;
            border-radius: 8px;
        }}

        /* Progress Bars */
        QProgressBar {{
            background-color: {p.bg_input};
            border: 1px solid {p.border_dim};
            border-radius: 3px;
            text-align: center;
            font-family: 'Consolas', 'JetBrains Mono', monospace;
            font-size: 9px;
            color: {p.text_primary};
            height: 10px;
        }}

        QProgressBar::chunk {{
            background-color: {p.accent_primary};
            border-radius: 2px;
        }}

        /* Tabs */
        QTabWidget::pane {{
            border: 1px solid {p.border_dim};
            background-color: {p.bg_panel};
            border-radius: 4px;
        }}

        QTabBar::tab {{
            background-color: {p.bg_base};
            color: {p.text_muted};
            padding: 8px 16px;
            border: 1px solid {p.border_dim};
            border-bottom: none;
            border-top-left-radius: 4px;
            border-top-right-radius: 4px;
            margin-right: 2px;
            font-weight: 600;
        }}

        QTabBar::tab:selected {{
            background-color: {p.bg_panel};
            color: {p.accent_primary};
            border-top: 2px solid {p.accent_primary};
        }}

        QTabBar::tab:hover:!selected {{
            background-color: {p.bg_card};
            color: {p.text_primary};
        }}

        /* Checkboxes & Radios */
        QCheckBox, QRadioButton {{
            color: {p.text_primary};
            spacing: 6px;
            font-size: 11px;
        }}

        QCheckBox::indicator, QRadioButton::indicator {{
            width: 14px;
            height: 14px;
            background-color: {p.bg_input};
            border: 1px solid {p.border_dim};
            border-radius: 3px;
        }}

        QRadioButton::indicator {{
            border-radius: 7px;
        }}

        QCheckBox::indicator:checked, QRadioButton::indicator:checked {{
            background-color: {p.accent_primary};
            border-color: {p.accent_primary};
        }}

        /* Scrollbars */
        QScrollBar:vertical {{
            border: none;
            background: {p.bg_base};
            width: 6px;
            margin: 0px;
        }}

        QScrollBar::handle:vertical {{
            background: {p.border_dim};
            min-height: 20px;
            border-radius: 3px;
        }}

        QScrollBar::handle:vertical:hover {{
            background: {p.accent_primary};
        }}

        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 0px;
        }}

        /* ToolTips */
        QToolTip {{
            background-color: {p.bg_panel};
            color: {p.text_primary};
            border: 1px solid {p.border_focus};
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 10px;
        }}

        /* Status Bar */
        QStatusBar {{
            background-color: {p.bg_panel};
            border-top: 1px solid {p.border_dim};
            color: {p.text_muted};
            font-family: 'Consolas', 'JetBrains Mono', monospace;
            font-size: 10px;
        }}
        """

# Global singleton
theme_manager = ThemeManager()
