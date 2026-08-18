"""
Aerostat GCS - 360° Azimuth Compass Rose Widget
Custom QPainter instrument displaying aerostat heading, gimbal relative bearing,
cardinal markers, and digital azimuth readouts.
"""
import math
from PyQt5.QtWidgets import QWidget
from PyQt5.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPolygonF, QPainterPath
from PyQt5.QtCore import Qt, QPointF, QRectF

from ..theme_manager import theme_manager

class CompassWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.heading = 0.0  # Aerostat compass heading (0 - 360)
        self.bearing = 0.0  # Gimbal line-of-sight bearing (0 - 360)
        
        self.setMinimumSize(140, 140)
        theme_manager.theme_changed.connect(lambda _: self.update())

    def set_heading_and_bearing(self, heading_deg: float, bearing_deg: float):
        self.heading = heading_deg % 360.0
        self.bearing = bearing_deg % 360.0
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
        radius = min(cx, cy) - 10.0

        # Background circular dial
        painter.setBrush(QBrush(p.compass_dial))
        painter.setPen(QPen(QColor(p.border_dim), 1.5))
        painter.drawEllipse(QPointF(cx, cy), radius, radius)

        # Draw outer degree graduation ticks
        font_cardinal = QFont("Consolas", 8, QFont.Bold)
        font_sub = QFont("Consolas", 6)

        for deg in range(0, 360, 10):
            rad = math.radians(deg - 90)
            is_major = (deg % 30 == 0)
            is_cardinal = (deg % 90 == 0)
            
            tick_len = 8 if is_cardinal else (6 if is_major else 3)
            p_pen = QPen(QColor(p.accent_primary if is_cardinal else p.border_dim), 1.5 if is_cardinal else 1.0)
            painter.setPen(p_pen)

            x1 = cx + (radius - tick_len) * math.cos(rad)
            y1 = cy + (radius - tick_len) * math.sin(rad)
            x2 = cx + radius * math.cos(rad)
            y2 = cy + radius * math.sin(rad)
            painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))

            # Cardinal & Intercardinal labels
            if deg % 45 == 0:
                cardinal_labels = {0: "N", 45: "NE", 90: "E", 135: "SE", 180: "S", 225: "SW", 270: "W", 315: "NW"}
                lbl = cardinal_labels.get(deg, "")
                lbl_r = radius - 18
                lx = cx + lbl_r * math.cos(rad)
                ly = cy + lbl_r * math.sin(rad)
                
                if deg == 0:
                    painter.setPen(QPen(QColor(p.accent_danger)))
                    painter.setFont(font_cardinal)
                elif is_cardinal:
                    painter.setPen(QPen(QColor(p.text_primary)))
                    painter.setFont(font_cardinal)
                else:
                    painter.setPen(QPen(QColor(p.text_muted)))
                    painter.setFont(font_sub)

                painter.drawText(QRectF(lx - 12, ly - 8, 24, 16), Qt.AlignCenter, lbl)

        # Gimbal Line-of-Sight Bearing Vector (Dashed line with arrow)
        bearing_rad = math.radians(self.bearing - 90)
        brg_pen = QPen(p.compass_bearing, 1.5, Qt.DashLine)
        painter.setPen(brg_pen)
        painter.drawLine(QPointF(cx, cy), QPointF(cx + (radius - 5) * math.cos(bearing_rad), cy + (radius - 5) * math.sin(bearing_rad)))
        
        # Gimbal Bearing Pip
        painter.setBrush(QBrush(p.compass_bearing))
        painter.setPen(Qt.NoPen)
        bx = cx + (radius - 6) * math.cos(bearing_rad)
        by = cy + (radius - 6) * math.sin(bearing_rad)
        painter.drawEllipse(QPointF(bx, by), 3.5, 3.5)

        # Aerostat Heading Needle (Center pivoted needle)
        painter.save()
        painter.translate(cx, cy)
        painter.rotate(self.heading)

        needle_len = radius - 16
        # North arrow (Red / Danger accent)
        north_poly = QPolygonF([
            QPointF(0, -needle_len),
            QPointF(-5, -6),
            QPointF(0, 0),
            QPointF(5, -6)
        ])
        painter.setBrush(QBrush(p.compass_needle))
        painter.setPen(Qt.NoPen)
        painter.drawPolygon(north_poly)

        # South tail (Dim / Primary accent)
        south_poly = QPolygonF([
            QPointF(0, needle_len * 0.7),
            QPointF(-4, 4),
            QPointF(0, 0),
            QPointF(4, 4)
        ])
        painter.setBrush(QBrush(QColor(p.text_dim)))
        painter.setPen(Qt.NoPen)
        painter.drawPolygon(south_poly)

        # Center pivot cap
        painter.setBrush(QBrush(QColor(p.bg_card)))
        painter.setPen(QPen(QColor(p.accent_primary), 1.5))
        painter.drawEllipse(QPointF(0, 0), 4.5, 4.5)

        painter.restore()

        # Bottom Digital Readout Box
        readout_rect = QRectF(cx - 45, cy + radius - 24, 90, 16)
        painter.setBrush(QBrush(QColor(p.bg_card)))
        painter.setPen(QPen(QColor(p.border_dim), 1.0))
        painter.drawRoundedRect(readout_rect, 3, 3)

        painter.setPen(QPen(QColor(p.accent_primary)))
        painter.setFont(QFont("Consolas", 8, QFont.Bold))
        painter.drawText(readout_rect, Qt.AlignCenter, f"{int(self.heading):03d}° HDG")
