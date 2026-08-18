"""
Aerostat GCS - Glass-Cockpit Electronic Flight Instrument System (EFIS) Artificial Horizon
Custom QPainter avionics instrument displaying pitch ladder, roll arc, boresight reticle,
and theme-adaptive sky/ground rendering.
"""
import math
from PyQt5.QtWidgets import QWidget
from PyQt5.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPolygonF, QPainterPath
from PyQt5.QtCore import Qt, QPointF, QRectF

from ..theme_manager import theme_manager

class ArtificialHorizon(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.pitch = 0.0  # degrees (+ = pitch up, - = pitch down)
        self.roll = 0.0   # degrees (+ = roll right, - = roll left)
        
        self.target_pitch = 0.0
        self.target_roll = 0.0
        
        self.setMinimumSize(180, 110)
        theme_manager.theme_changed.connect(lambda _: self.update())

    def set_attitude(self, pitch_deg: float, roll_deg: float):
        """Sets target attitude angles with smooth update."""
        self.pitch = pitch_deg
        self.roll = roll_deg
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)

        p = theme_manager.current
        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h / 2.0

        # Outer rounded clip boundary
        rect = QRectF(0, 0, w, h)
        clip_path = QPainterPath()
        clip_path.addRoundedRect(rect, 6, 6)
        painter.setClipPath(clip_path)

        # Background Base
        painter.fillRect(rect, p.horizon_sky)

        # Apply Roll rotation & Pitch translation
        painter.save()
        painter.translate(cx, cy)
        painter.rotate(-self.roll)

        # Pitch scale: 2.2 pixels per degree
        pitch_scale = 2.2
        pitch_offset = self.pitch * pitch_scale

        # Ground Polygon
        ground_poly = QPolygonF([
            QPointF(-w * 2, pitch_offset),
            QPointF(w * 2, pitch_offset),
            QPointF(w * 2, h * 3),
            QPointF(-w * 2, h * 3)
        ])
        painter.setBrush(QBrush(p.horizon_ground))
        painter.setPen(Qt.NoPen)
        painter.drawPolygon(ground_poly)

        # Horizon Line
        horizon_pen = QPen(p.horizon_line, 2.0)
        painter.setPen(horizon_pen)
        painter.drawLine(QPointF(-w * 2, pitch_offset), QPointF(w * 2, pitch_offset))

        # Pitch Ladder Bars
        pitch_pen = QPen(p.horizon_pitch, 1.2)
        painter.setPen(pitch_pen)
        font = QFont("Consolas", 7, QFont.Bold)
        painter.setFont(font)

        for deg in range(-40, 41, 10):
            if deg == 0:
                continue
            y = pitch_offset - (deg * pitch_scale)
            is_major = (deg % 20 == 0)
            bar_w = 34 if is_major else 20

            if deg > 0:
                # Positive Pitch (Sky) - Solid line
                painter.drawLine(QPointF(-bar_w, y), QPointF(-8, y))
                painter.drawLine(QPointF(8, y), QPointF(bar_w, y))
                # Downward tick marks on edges
                painter.drawLine(QPointF(-bar_w, y), QPointF(-bar_w, y + 4))
                painter.drawLine(QPointF(bar_w, y), QPointF(bar_w, y + 4))
            else:
                # Negative Pitch (Ground) - Dashed ladder
                painter.setPen(QPen(p.horizon_pitch, 1.2, Qt.DashLine))
                painter.drawLine(QPointF(-bar_w, y), QPointF(-8, y))
                painter.drawLine(QPointF(8, y), QPointF(bar_w, y))
                # Upward tick marks on edges
                painter.setPen(pitch_pen)
                painter.drawLine(QPointF(-bar_w, y), QPointF(-bar_w, y - 4))
                painter.drawLine(QPointF(bar_w, y), QPointF(bar_w, y - 4))

            # Numerical labels
            if is_major:
                painter.drawText(QRectF(bar_w + 4, y - 6, 25, 12), Qt.AlignLeft | Qt.AlignVCenter, f"{abs(deg)}°")
                painter.drawText(QRectF(-bar_w - 29, y - 6, 25, 12), Qt.AlignRight | Qt.AlignVCenter, f"{abs(deg)}°")

        painter.restore()

        # Fixed Aircraft Boresight Reference Symbol
        ac_pen = QPen(p.aircraft_symbol, 2.2)
        painter.setPen(ac_pen)
        painter.setBrush(QBrush(p.aircraft_symbol))

        # Center dot
        painter.drawEllipse(QPointF(cx, cy), 2.5, 2.5)
        # Left wing bar
        painter.drawLine(QPointF(cx - 36, cy), QPointF(cx - 12, cy))
        painter.drawLine(QPointF(cx - 12, cy), QPointF(cx - 12, cy + 5))
        # Right wing bar
        painter.drawLine(QPointF(cx + 12, cy), QPointF(cx + 36, cy))
        painter.drawLine(QPointF(cx + 12, cy), QPointF(cx + 12, cy + 5))

        # Top Roll Scale Arc & Bank Pointer
        roll_radius = min(cx, cy) - 6
        if roll_radius > 30:
            arc_pen = QPen(p.horizon_pitch, 1.0)
            painter.setPen(arc_pen)
            
            # Roll ticks (0, 10, 20, 30, 45, 60 deg)
            for angle_deg in [0, 10, 20, 30, 45, 60, -10, -20, -30, -45, -60]:
                rad = math.radians(angle_deg - 90)
                len_tick = 6 if abs(angle_deg) in [0, 30, 60] else 3
                x1 = cx + (roll_radius - len_tick) * math.cos(rad)
                y1 = cy + (roll_radius - len_tick) * math.sin(rad)
                x2 = cx + roll_radius * math.cos(rad)
                y2 = cy + roll_radius * math.sin(rad)
                painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))

            # Moving Roll Pointer Triangle
            roll_rad = math.radians(-self.roll - 90)
            px = cx + (roll_radius - 8) * math.cos(roll_rad)
            py = cy + (roll_radius - 8) * math.sin(roll_rad)
            
            pointer_poly = QPolygonF([
                QPointF(px, py),
                QPointF(px - 4 * math.sin(roll_rad), py + 4 * math.cos(roll_rad)),
                QPointF(px + 4 * math.sin(roll_rad), py - 4 * math.cos(roll_rad))
            ])
            painter.setBrush(QBrush(p.aircraft_symbol))
            painter.setPen(Qt.NoPen)
            painter.drawPolygon(pointer_poly)

        # Digital Readouts on Bottom
        painter.setPen(QPen(QColor(p.text_primary)))
        readout_font = QFont("Consolas", 8, QFont.Bold)
        painter.setFont(readout_font)
        
        sign_p = "+" if self.pitch >= 0 else ""
        sign_r = "+" if self.roll >= 0 else ""
        painter.drawText(QRectF(8, h - 18, 80, 14), Qt.AlignLeft, f"P: {sign_p}{self.pitch:.1f}°")
        painter.drawText(QRectF(w - 88, h - 18, 80, 14), Qt.AlignRight, f"R: {sign_r}{self.roll:.1f}°")

        # Frame border
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(QColor(p.border_dim), 1.0))
        painter.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), 6, 6)
