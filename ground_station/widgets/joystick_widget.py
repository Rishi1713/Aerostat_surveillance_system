"""
Aerostat GCS - 2D Avionics Virtual Trackpad & Joystick Controller
Custom QPainter widget providing touch / mouse drag gimbal deflection,
concentric range rings, deflection vector line, and rate / position modes.
"""
import math
from PyQt5.QtWidgets import QWidget
from PyQt5.QtGui import QPainter, QPen, QBrush, QColor, QFont, QRadialGradient
from PyQt5.QtCore import Qt, QPointF, QRectF, pyqtSignal

from ..theme_manager import theme_manager
from ..config import config

class JoystickWidget(QWidget):
    # Emits normalized deflection (x: -1.0 to 1.0, y: -1.0 to 1.0)
    joystick_moved = pyqtSignal(float, float)
    joystick_released = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.norm_x = 0.0  # -1.0 (Left) to +1.0 (Right)
        self.norm_y = 0.0  # -1.0 (Up) to +1.0 (Down)
        self.is_dragging = False
        
        self.mode = config.get("joystick_mode", "spring")  # "spring" or "hold"
        self.sensitivity = config.get("joystick_sensitivity", 1.0)
        
        self.setMinimumSize(140, 140)
        theme_manager.theme_changed.connect(lambda _: self.update())

    def set_mode(self, mode: str):
        self.mode = mode
        if self.mode == "spring" and not self.is_dragging:
            self.reset_to_center()

    def set_sensitivity(self, sensitivity: float):
        self.sensitivity = sensitivity

    def reset_to_center(self):
        self.norm_x = 0.0
        self.norm_y = 0.0
        self.update()
        self.joystick_released.emit()

    def set_normalized_position(self, norm_x: float, norm_y: float):
        self.norm_x = max(-1.0, min(1.0, norm_x))
        self.norm_y = max(-1.0, min(1.0, norm_y))
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.is_dragging = True
            self._process_mouse(event.pos())

    def mouseMoveEvent(self, event):
        if self.is_dragging:
            self._process_mouse(event.pos())

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.is_dragging = False
            if self.mode == "spring":
                self.reset_to_center()
            else:
                self.joystick_released.emit()

    def _process_mouse(self, pos):
        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h / 2.0
        max_radius = min(cx, cy) - 16.0

        rel_x = pos.x() - cx
        rel_y = pos.y() - cy
        dist = math.hypot(rel_x, rel_y)

        if dist > max_radius:
            angle = math.atan2(rel_y, rel_x)
            clamped_x = max_radius * math.cos(angle)
            clamped_y = max_radius * math.sin(angle)
        else:
            clamped_x = rel_x
            clamped_y = rel_y

        self.norm_x = clamped_x / max_radius
        self.norm_y = clamped_y / max_radius
        self.update()

        # Emit scaled command
        scaled_x = self.norm_x * self.sensitivity
        scaled_y = self.norm_y * self.sensitivity
        self.joystick_moved.emit(scaled_x, scaled_y)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)

        p = theme_manager.current
        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h / 2.0
        max_radius = min(cx, cy) - 16.0

        # Base background
        rect = QRectF(0, 0, w, h)
        painter.setBrush(QBrush(p.joystick_bg))
        painter.setPen(QPen(QColor(p.border_dim), 1.0))
        painter.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 6, 6)

        # Concentric distance rings
        grid_pen = QPen(p.joystick_grid, 1.0, Qt.DotLine)
        painter.setPen(grid_pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(QPointF(cx, cy), max_radius * 0.33, max_radius * 0.33)
        painter.drawEllipse(QPointF(cx, cy), max_radius * 0.66, max_radius * 0.66)
        painter.drawEllipse(QPointF(cx, cy), max_radius, max_radius)

        # Coordinate crosshairs
        cross_pen = QPen(p.joystick_grid, 1.0)
        painter.setPen(cross_pen)
        painter.drawLine(QPointF(cx - max_radius, cy), QPointF(cx + max_radius, cy))
        painter.drawLine(QPointF(cx, cy - max_radius), QPointF(cx, cy + max_radius))

        # Puck coordinate
        puck_x = cx + (self.norm_x * max_radius)
        puck_y = cy + (self.norm_y * max_radius)

        # Deflection vector line from center
        if math.hypot(self.norm_x, self.norm_y) > 0.05:
            vector_pen = QPen(QColor(p.accent_primary), 1.5, Qt.DashLine)
            painter.setPen(vector_pen)
            painter.drawLine(QPointF(cx, cy), QPointF(puck_x, puck_y))

        # Glowing Puck
        radial_grad = QRadialGradient(QPointF(puck_x, puck_y), 16)
        c_glow = QColor(p.accent_primary)
        c_glow.setAlpha(120)
        radial_grad.setColorAt(0.0, QColor("#ffffff"))
        radial_grad.setColorAt(0.4, p.joystick_puck)
        radial_grad.setColorAt(1.0, QColor(0, 0, 0, 0))

        painter.setBrush(QBrush(radial_grad))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPointF(puck_x, puck_y), 16, 16)

        # Puck Center Dot
        painter.setBrush(QBrush(QColor("#ffffff")))
        painter.setPen(QPen(p.joystick_puck, 1.5))
        painter.drawEllipse(QPointF(puck_x, puck_y), 5, 5)

        # Mode text badge in top corner
        painter.setPen(QPen(QColor(p.text_dim)))
        painter.setFont(QFont("Consolas", 7, QFont.Bold))
        mode_text = "SPRING RATE" if self.mode == "spring" else "HOLD POSITION"
        painter.drawText(QRectF(6, 4, 80, 12), Qt.AlignLeft, mode_text)
