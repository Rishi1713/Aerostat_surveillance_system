"""
Aerostat GCS - Primary Surveillance Video Player & Viewport
High-performance video renderer with digital zoom, HUD reticles,
synthetic test feed fallback, and real-time palette filters.
"""
import time
import math
import numpy as np
import cv2
from PyQt5.QtWidgets import QWidget
from PyQt5.QtGui import QPainter, QImage, QPixmap, QPen, QBrush, QColor, QFont, QPainterPath
from PyQt5.QtCore import Qt, QRect, QRectF, QPoint, QPointF, QTimer, pyqtSignal

from ..theme_manager import theme_manager
from ..config import config

class VideoPlayer(QWidget):
    zoom_changed = pyqtSignal(float)
    snapshot_triggered = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_frame = None  # numpy ndarray (BGR)
        self.last_frame_time = 0
        self.client_fps = 0.0
        
        # Digital Zoom & Pan state
        self.zoom = 1.0
        self.min_zoom = 1.0
        self.max_zoom = 4.0
        self.pan_offset = QPointF(0, 0)
        self._is_panning = False
        self._pan_start = QPoint(0, 0)

        # Tactical overlays & Filter
        self.palette = "normal"  # "normal", "white_hot", "black_hot", "ironbow", "nvg"
        self.reticle_style = config.get("crosshair_style", "tactical")
        self.show_reticle = config.get("show_crosshair", True)
        self.show_grid = config.get("show_grid", False)
        
        # Recording banner state
        self.is_recording = False
        self.recording_timer_text = "00:00"

        # Snapshot flash animation state
        self._flash_alpha = 0
        self._flash_timer = QTimer(self)
        self._flash_timer.setInterval(25)
        self._flash_timer.timeout.connect(self._decay_flash)

        # Synthetic generator timer for offline test feed
        self._synth_timer = QTimer(self)
        self._synth_timer.setInterval(33)  # ~30 FPS
        self._synth_timer.timeout.connect(self._on_synth_tick)
        self._synth_timer.start()
        self._synth_step = 0

        self.setMinimumSize(480, 270)
        self.setMouseTracking(True)
        theme_manager.theme_changed.connect(lambda _: self.update())

    def set_frame(self, frame_bgr: np.ndarray):
        """Called when new frame arrives from network stream."""
        self.current_frame = frame_bgr
        self.last_frame_time = time.time()
        self.update()

    def set_fps(self, fps: float):
        self.client_fps = fps

    def set_palette(self, palette_name: str):
        self.palette = palette_name
        self.update()

    def set_zoom(self, zoom_val: float):
        self.zoom = max(self.min_zoom, min(self.max_zoom, zoom_val))
        if self.zoom == 1.0:
            self.pan_offset = QPointF(0, 0)
        self.zoom_changed.emit(self.zoom)
        self.update()

    def adjust_zoom(self, delta: float):
        self.set_zoom(self.zoom + delta)

    def trigger_flash(self):
        """Triggers high-visibility white shutter flash effect."""
        self._flash_alpha = 180
        self._flash_timer.start()
        self.update()

    def _decay_flash(self):
        self._flash_alpha = max(0, self._flash_alpha - 30)
        if self._flash_alpha == 0:
            self._flash_timer.stop()
        self.update()

    def set_recording_status(self, recording: bool, elapsed_sec: int = 0):
        self.is_recording = recording
        mins = elapsed_sec // 60
        secs = elapsed_sec % 60
        self.recording_timer_text = f"{mins:02d}:{secs:02d}"
        self.update()

    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        if delta > 0:
            self.adjust_zoom(0.25)
        elif delta < 0:
            self.adjust_zoom(-0.25)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.zoom > 1.0:
            self._is_panning = True
            self._pan_start = event.pos()

    def mouseMoveEvent(self, event):
        if self._is_panning and self.zoom > 1.0:
            delta = event.pos() - self._pan_start
            self._pan_start = event.pos()
            self.pan_offset += QPointF(delta.x(), delta.y())
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._is_panning = False

    def _on_synth_tick(self):
        """Generates synthetic test feed if live stream is disconnected for > 2 seconds."""
        if time.time() - self.last_frame_time > 2.0:
            self._synth_step += 1
            self.update()

    def _generate_synthetic_frame(self, w: int, h: int) -> np.ndarray:
        """Draws dynamic surveillance test pattern when offline."""
        img = np.zeros((h, w, 3), dtype=np.uint8)
        img[:] = (12, 18, 28)

        # Grid lines
        for x in range(0, w, 40):
            cv2.line(img, (x, 0), (x, h), (20, 32, 48), 1)
        for y in range(0, h, 40):
            cv2.line(img, (0, y), (w, y), (20, 32, 48), 1)

        # Concentric radar rings
        cx, cy = w // 2, h // 2
        for r in [60, 120, 180, 240]:
            cv2.circle(img, (cx, cy), r, (28, 48, 70), 1)

        # Rotating radar sweep vector
        angle = (self._synth_step * 3) % 360
        rad = math.radians(angle)
        sx = int(cx + 240 * math.cos(rad))
        sy = int(cy + 240 * math.sin(rad))
        cv2.line(img, (cx, cy), (sx, sy), (0, 210, 255), 1)

        # Simulated moving tracking target
        tx = int(cx + 140 * math.cos(math.radians(angle * 0.4)))
        ty = int(cy + 90 * math.sin(math.radians(angle * 0.4)))
        cv2.rectangle(img, (tx - 12, ty - 12), (tx + 12, ty + 12), (0, 230, 118), 1)
        cv2.putText(img, "TGT-01 [SIM]", (tx + 16, ty - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 230, 118), 1)

        # Offline Banner
        cv2.putText(img, "AIR UNIT LINK SEARCHING...", (cx - 130, cy - 80), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 210, 255), 1)
        cv2.putText(img, f"TARGET: {config.base_url} [SYNTHETIC TEST VIEWPORT]", (cx - 170, cy - 55), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (148, 163, 184), 1)

        return img

    def _apply_palette_filter(self, frame_bgr: np.ndarray) -> np.ndarray:
        """Applies real-time FLIR, NVG, or monochrome thermal filters."""
        if self.palette == "normal":
            return frame_bgr

        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)

        if self.palette == "white_hot":
            return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
        elif self.palette == "black_hot":
            inv_gray = 255 - gray
            return cv2.cvtColor(inv_gray, cv2.COLOR_GRAY2BGR)
        elif self.palette == "ironbow":
            return cv2.applyColorMap(gray, cv2.COLORMAP_INFERNO)
        elif self.palette == "nvg":
            nvg_frame = np.zeros_like(frame_bgr)
            nvg_frame[:, :, 1] = np.clip(gray.astype(np.uint16) * 1.2, 0, 255).astype(np.uint8)
            nvg_frame[:, :, 0] = (gray * 0.15).astype(np.uint8)
            nvg_frame[:, :, 2] = (gray * 0.1).astype(np.uint8)
            return nvg_frame
        return frame_bgr

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)

        p = theme_manager.current
        w = self.width()
        h = self.height()

        # 1. Acquire Frame (Live or Synthetic)
        is_live = (self.current_frame is not None) and (time.time() - self.last_frame_time <= 2.0)
        if is_live:
            raw_frame = self.current_frame
        else:
            raw_frame = self._generate_synthetic_frame(w, h)

        # Apply palette filter
        filtered_bgr = self._apply_palette_filter(raw_frame)
        fh, fw = filtered_bgr.shape[:2]

        # Convert to QImage
        rgb_frame = cv2.cvtColor(filtered_bgr, cv2.COLOR_BGR2RGB)
        bytes_per_line = 3 * fw
        q_img = QImage(rgb_frame.data, fw, fh, bytes_per_line, QImage.Format_RGB888)

        # 2. Render Scaled & Zoomed Frame preserving 16:9 Aspect Ratio
        target_aspect = 16.0 / 9.0
        widget_aspect = w / max(1, h)

        if widget_aspect > target_aspect:
            draw_h = h
            draw_w = int(h * target_aspect)
        else:
            draw_w = w
            draw_h = int(w / target_aspect)

        dest_x = (w - draw_w) / 2.0
        dest_y = (h - draw_h) / 2.0

        # Background letterbox
        painter.fillRect(0, 0, w, h, QColor("#020408"))

        painter.save()
        painter.translate(w / 2.0 + self.pan_offset.x(), h / 2.0 + self.pan_offset.y())
        painter.scale(self.zoom, self.zoom)
        painter.translate(-w / 2.0, -h / 2.0)
        
        painter.drawImage(QRectF(dest_x, dest_y, draw_w, draw_h), q_img)
        painter.restore()

        # 3. Tactical Corner Brackets
        corner_pen = QPen(QColor(p.accent_primary), 2.0)
        painter.setPen(corner_pen)
        margin = 12
        bracket_len = 20

        # Top-Left
        painter.drawLine(margin, margin, margin + bracket_len, margin)
        painter.drawLine(margin, margin, margin, margin + bracket_len)
        # Top-Right
        painter.drawLine(w - margin, margin, w - margin - bracket_len, margin)
        painter.drawLine(w - margin, margin, w - margin, margin + bracket_len)
        # Bottom-Left
        painter.drawLine(margin, h - margin, margin + bracket_len, h - margin)
        painter.drawLine(margin, h - margin, margin, h - margin - bracket_len)
        # Bottom-Right
        painter.drawLine(w - margin, h - margin, w - margin - bracket_len, h - margin)
        painter.drawLine(w - margin, h - margin, w - margin, h - margin - bracket_len)

        # 4. Reticle Overlays
        cx = w / 2.0
        cy = h / 2.0

        if self.show_reticle:
            reticle_pen = QPen(QColor(p.accent_primary), 1.2)
            painter.setPen(reticle_pen)
            
            if self.reticle_style == "tactical":
                # Center circle with cross and mil dots
                painter.drawEllipse(QPointF(cx, cy), 32, 32)
                painter.drawEllipse(QPointF(cx, cy), 6, 6)
                painter.drawLine(QPointF(cx - 50, cy), QPointF(cx - 12, cy))
                painter.drawLine(QPointF(cx + 12, cy), QPointF(cx + 50, cy))
                painter.drawLine(QPointF(cx, cy - 50), QPointF(cx, cy - 12))
                painter.drawLine(QPointF(cx, cy + 12), QPointF(cx, cy + 50))
            elif self.reticle_style == "mil_dot":
                painter.drawLine(QPointF(cx - 60, cy), QPointF(cx + 60, cy))
                painter.drawLine(QPointF(cx, cy - 60), QPointF(cx, cy + 60))
                for off in [-40, -20, 20, 40]:
                    painter.drawEllipse(QPointF(cx + off, cy), 1.5, 1.5)
                    painter.drawEllipse(QPointF(cx, cy + off), 1.5, 1.5)
            elif self.reticle_style == "brackets":
                b_size = 28
                painter.drawRect(QRectF(cx - b_size, cy - b_size, b_size * 2, b_size * 2))
                painter.drawEllipse(QPointF(cx, cy), 2, 2)
            elif self.reticle_style == "simple":
                painter.drawLine(QPointF(cx - 18, cy), QPointF(cx + 18, cy))
                painter.drawLine(QPointF(cx, cy - 18), QPointF(cx, cy + 18))

        if self.show_grid:
            grid_pen = QPen(QColor(p.accent_primary), 0.8, Qt.DotLine)
            painter.setPen(grid_pen)
            painter.drawLine(QPointF(w / 3.0, 0), QPointF(w / 3.0, h))
            painter.drawLine(QPointF(2 * w / 3.0, 0), QPointF(2 * w / 3.0, h))
            painter.drawLine(QPointF(0, h / 3.0), QPointF(w, h / 3.0))
            painter.drawLine(QPointF(0, 2 * h / 3.0), QPointF(w, 2 * h / 3.0))

        # 5. OSD Status Badges & HUD Chips
        font_osd = QFont("Consolas", 8, QFont.Bold)
        painter.setFont(font_osd)

        # Top-Left: Live Feed Status & FPS
        badge_rect = QRectF(margin + 6, margin + 6, 170, 20)
        painter.setBrush(QBrush(QColor(11, 16, 26, 180)))
        painter.setPen(QPen(QColor(p.border_dim), 1.0))
        painter.drawRoundedRect(badge_rect, 3, 3)

        dot_color = QColor(p.accent_secondary if is_live else p.accent_danger)
        painter.setBrush(QBrush(dot_color))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPointF(margin + 16, margin + 16), 3.5, 3.5)

        painter.setPen(QPen(dot_color))
        status_lbl = "LIVE STREAM" if is_live else "LINK STANDBY"
        painter.drawText(QRectF(margin + 25, margin + 6, 140, 20), Qt.AlignVCenter | Qt.AlignLeft, f"{status_lbl} | {self.client_fps:.1f} FPS")

        # Top-Right: Zoom & Palette Chip
        zoom_rect = QRectF(w - margin - 150, margin + 6, 144, 20)
        painter.setBrush(QBrush(QColor(11, 16, 26, 180)))
        painter.setPen(QPen(QColor(p.border_dim), 1.0))
        painter.drawRoundedRect(zoom_rect, 3, 3)

        painter.setPen(QPen(QColor(p.accent_primary)))
        painter.drawText(zoom_rect, Qt.AlignCenter, f"ZOOM: {self.zoom:.1f}x | {self.palette.upper()}")

        # Active Recording Banner
        if self.is_recording:
            rec_rect = QRectF(margin + 6, margin + 32, 100, 22)
            painter.setBrush(QBrush(QColor(255, 61, 113, 200)))
            painter.setPen(QPen(QColor("#ffffff"), 1.0))
            painter.drawRoundedRect(rec_rect, 3, 3)

            # Blinking red dot
            if int(time.time() * 2) % 2 == 0:
                painter.setBrush(QBrush(QColor("#ffffff")))
                painter.setPen(Qt.NoPen)
                painter.drawEllipse(QPointF(margin + 18, margin + 43), 4, 4)

            painter.setPen(QPen(QColor("#ffffff")))
            painter.drawText(QRectF(margin + 28, margin + 32, 70, 22), Qt.AlignVCenter | Qt.AlignLeft, f"REC {self.recording_timer_text}")

        # 6. Snapshot Flash Overlay
        if self._flash_alpha > 0:
            painter.fillRect(0, 0, w, h, QColor(255, 255, 255, self._flash_alpha))
