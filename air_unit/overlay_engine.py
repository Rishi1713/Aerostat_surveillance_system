"""
Aerostat Surveillance System - Tactical HUD & Telemetry Overlay Engine
Renders professional defense/aerospace-grade visual overlays onto OpenCV video frames.
Includes dynamic reticles, system diagnostics, artificial horizon, azimuth/elevation tapes, and geodata.
"""
import time
import math
import cv2
import numpy as np
from . import config

class OverlayEngine:
    def __init__(self):
        self.config = config.OVERLAY_CONFIG.copy()
        self.start_time = time.time()
        self.frame_count = 0
        self.last_fps_calc = time.time()
        self.measured_fps = 30.0

    def update_config(self, new_config: dict):
        """Update active overlay options dynamically."""
        self.config.update(new_config)

    def draw_text_with_shadow(self, img, text, pos, font_scale=0.45, color=(0, 240, 255), thickness=1, font=cv2.FONT_HERSHEY_SIMPLEX):
        """Draw crisp text with a high-contrast dark border for readability against any background."""
        x, y = int(pos[0]), int(pos[1])
        # Outline / shadow
        cv2.putText(img, text, (x + 1, y + 1), font, font_scale, (0, 0, 0), thickness + 2, cv2.LINE_AA)
        cv2.putText(img, text, (x - 1, y - 1), font, font_scale, (0, 0, 0), thickness + 2, cv2.LINE_AA)
        cv2.putText(img, text, (x + 1, y - 1), font, font_scale, (0, 0, 0), thickness + 2, cv2.LINE_AA)
        cv2.putText(img, text, (x - 1, y + 1), font, font_scale, (0, 0, 0), thickness + 2, cv2.LINE_AA)
        # Main text
        cv2.putText(img, text, (x, y), font, font_scale, color, thickness, cv2.LINE_AA)

    def _draw_corner_brackets(self, img, w, h, hud_color):
        """Draw tactical corner framing brackets."""
        length = int(min(w, h) * 0.05)
        offset = 18
        th = 2

        # Top-Left
        cv2.line(img, (offset, offset), (offset + length, offset), hud_color, th, cv2.LINE_AA)
        cv2.line(img, (offset, offset), (offset, offset + length), hud_color, th, cv2.LINE_AA)
        # Top-Right
        cv2.line(img, (w - offset, offset), (w - offset - length, offset), hud_color, th, cv2.LINE_AA)
        cv2.line(img, (w - offset, offset), (w - offset, offset + length), hud_color, th, cv2.LINE_AA)
        # Bottom-Left
        cv2.line(img, (offset, h - offset), (offset + length, h - offset), hud_color, th, cv2.LINE_AA)
        cv2.line(img, (offset, h - offset), (offset, h - offset - length), hud_color, th, cv2.LINE_AA)
        # Bottom-Right
        cv2.line(img, (w - offset, h - offset), (w - offset - length, h - offset), hud_color, th, cv2.LINE_AA)
        cv2.line(img, (w - offset, h - offset), (w - offset, h - offset - length), hud_color, th, cv2.LINE_AA)

    def _draw_crosshair(self, img, cx, cy, style="tactical", hud_color=(0, 240, 255)):
        """Draw center targeting crosshair based on selected style."""
        if style == "tactical":
            # Outer mil-dot ring
            r_outer = 48
            r_inner = 18
            cv2.circle(img, (cx, cy), r_outer, hud_color, 1, cv2.LINE_AA)
            cv2.circle(img, (cx, cy), 3, (0, 255, 136), -1, cv2.LINE_AA) # Center dot

            # 4-axis lines with center cutout
            cv2.line(img, (cx - r_outer - 15, cy), (cx - r_inner, cy), hud_color, 1, cv2.LINE_AA)
            cv2.line(img, (cx + r_inner, cy), (cx + r_outer + 15, cy), hud_color, 1, cv2.LINE_AA)
            cv2.line(img, (cx, cy - r_outer - 15), (cx, cy - r_inner), hud_color, 1, cv2.LINE_AA)
            cv2.line(img, (cx, cy + r_inner), (cx, cy + r_outer + 15), hud_color, 1, cv2.LINE_AA)

            # Mil hash marks
            for dist in [-32, 32]:
                cv2.line(img, (cx + dist, cy - 4), (cx + dist, cy + 4), hud_color, 1, cv2.LINE_AA)
                cv2.line(img, (cx - 4, cy + dist), (cx + 4, cy + dist), hud_color, 1, cv2.LINE_AA)

        elif style == "mil_dot":
            gap = 12
            arm = 60
            cv2.line(img, (cx - arm, cy), (cx - gap, cy), hud_color, 1, cv2.LINE_AA)
            cv2.line(img, (cx + gap, cy), (cx + arm, cy), hud_color, 1, cv2.LINE_AA)
            cv2.line(img, (cx, cy - arm), (cx, cy - gap), hud_color, 1, cv2.LINE_AA)
            cv2.line(img, (cx, cy + gap), (cx, cy + arm), hud_color, 1, cv2.LINE_AA)
            for d in [20, 35, 50]:
                cv2.circle(img, (cx + d, cy), 1, hud_color, -1, cv2.LINE_AA)
                cv2.circle(img, (cx - d, cy), 1, hud_color, -1, cv2.LINE_AA)
                cv2.circle(img, (cx, cy + d), 1, hud_color, -1, cv2.LINE_AA)
                cv2.circle(img, (cx, cy - d), 1, hud_color, -1, cv2.LINE_AA)

        elif style == "brackets":
            box_s = 28
            b_len = 10
            # Target box brackets
            cv2.line(img, (cx - box_s, cy - box_s), (cx - box_s + b_len, cy - box_s), hud_color, 2, cv2.LINE_AA)
            cv2.line(img, (cx - box_s, cy - box_s), (cx - box_s, cy - box_s + b_len), hud_color, 2, cv2.LINE_AA)
            cv2.line(img, (cx + box_s, cy - box_s), (cx + box_s - b_len, cy - box_s), hud_color, 2, cv2.LINE_AA)
            cv2.line(img, (cx + box_s, cy - box_s), (cx + box_s, cy - box_s + b_len), hud_color, 2, cv2.LINE_AA)
            cv2.line(img, (cx - box_s, cy + box_s), (cx - box_s + b_len, cy + box_s), hud_color, 2, cv2.LINE_AA)
            cv2.line(img, (cx - box_s, cy + box_s), (cx - box_s, cy + box_s - b_len), hud_color, 2, cv2.LINE_AA)
            cv2.line(img, (cx + box_s, cy + box_s), (cx + box_s - b_len, cy + box_s), hud_color, 2, cv2.LINE_AA)
            cv2.line(img, (cx + box_s, cy + box_s), (cx + box_s, cy + box_s - b_len), hud_color, 2, cv2.LINE_AA)
            cv2.circle(img, (cx, cy), 2, hud_color, -1, cv2.LINE_AA)

        else: # Simple
            cv2.line(img, (cx - 20, cy), (cx + 20, cy), hud_color, 1, cv2.LINE_AA)
            cv2.line(img, (cx, cy - 20), (cx, cy + 20), hud_color, 1, cv2.LINE_AA)

    def _draw_artificial_horizon(self, img, cx, cy, pitch, roll, hud_color):
        """Draw miniature pitch/roll artificial horizon indicator."""
        # Convert pitch/roll to pixels & rotation
        rad_roll = math.radians(-roll)
        pitch_offset = int(pitch * 2.5) # 2.5px per deg pitch

        center_y = cy + pitch_offset
        bar_len = 50

        # Rotate line by roll angle
        dx = int(bar_len * math.cos(rad_roll))
        dy = int(bar_len * math.sin(rad_roll))

        # Horizon line with center gap
        x1, y1 = cx - dx, center_y - dy
        x2, y2 = cx - int(dx * 0.2), center_y - int(dy * 0.2)
        x3, y3 = cx + int(dx * 0.2), center_y + int(dy * 0.2)
        x4, y4 = cx + dx, center_y + dy

        cv2.line(img, (x1, y1), (x2, y2), hud_color, 1, cv2.LINE_AA)
        cv2.line(img, (x3, y3), (x4, y4), hud_color, 1, cv2.LINE_AA)

        # Fixed aircraft reference symbol
        cv2.line(img, (cx - 10, cy), (cx - 3, cy), (0, 255, 136), 2, cv2.LINE_AA)
        cv2.line(img, (cx + 3, cy), (cx + 10, cy), (0, 255, 136), 2, cv2.LINE_AA)
        cv2.circle(img, (cx, cy), 2, (0, 255, 136), -1, cv2.LINE_AA)

    def _draw_gimbal_scales(self, img, w, h, pan, tilt, hud_color):
        """Draw Azimuth tape at top and Elevation bar on right side."""
        # Azimuth Scale (Top Center)
        tape_y = 52
        tape_w = 200
        cx = w // 2
        
        cv2.line(img, (cx - tape_w // 2, tape_y), (cx + tape_w // 2, tape_y), (80, 80, 80), 1, cv2.LINE_AA)
        
        # Center marker triangle
        pts = np.array([[cx, tape_y + 6], [cx - 5, tape_y + 12], [cx + 5, tape_y + 12]], np.int32)
        cv2.fillPoly(img, [pts], hud_color)

        # Pan degrees readout
        pan_sign = "+" if pan > 0 else ""
        pan_txt = f"AZ: {pan_sign}{pan:05.1f} deg"
        self.draw_text_with_shadow(img, pan_txt, (cx - 45, tape_y - 6), 0.42, hud_color, 1)

        # Elevation Scale (Right Side)
        bar_x = w - 45
        bar_h = 160
        cy = h // 2
        
        cv2.line(img, (bar_x, cy - bar_h // 2), (bar_x, cy + bar_h // 2), (80, 80, 80), 1, cv2.LINE_AA)
        
        # Indicator on elevation scale
        tilt_ratio = (tilt - config.TILT_MIN_ANGLE) / (config.TILT_MAX_ANGLE - config.TILT_MIN_ANGLE)
        tilt_y = int((cy - bar_h // 2) + tilt_ratio * bar_h)
        
        pts_tilt = np.array([[bar_x - 6, tilt_y], [bar_x - 12, tilt_y - 4], [bar_x - 12, tilt_y + 4]], np.int32)
        cv2.fillPoly(img, [pts_tilt], hud_color)

        # Tilt degrees readout
        tilt_sign = "+" if tilt > 0 else ""
        tilt_txt = f"EL: {tilt_sign}{tilt:04.1f} deg"
        self.draw_text_with_shadow(img, tilt_txt, (bar_x - 85, cy + 5), 0.40, hud_color, 1)

    def render(self, frame: np.ndarray, telemetry: dict) -> np.ndarray:
        """Render complete tactical HUD overlay onto the given frame."""
        if frame is None:
            return frame

        # Update FPS measurement
        self.frame_count += 1
        now = time.time()
        if now - self.last_fps_calc >= 0.5:
            self.measured_fps = self.frame_count / (now - self.last_fps_calc)
            self.frame_count = 0
            self.last_fps_calc = now

        h, w = frame.shape[:2]
        cx, cy = w // 2, h // 2
        hud_color = tuple(self.config.get("hud_color", (0, 240, 255)))
        accent_color = tuple(self.config.get("accent_color", (0, 255, 136)))
        warning_color = tuple(self.config.get("warning_color", (0, 165, 255)))

        # 1. Corner Framing Brackets
        self._draw_corner_brackets(frame, w, h, hud_color)

        # 2. Rule of thirds / Tactical Grid (if enabled)
        if self.config.get("show_grid", False):
            grid_c = (50, 50, 50)
            cv2.line(frame, (w // 3, 0), (w // 3, h), grid_c, 1, cv2.LINE_AA)
            cv2.line(frame, (2 * w // 3, 0), (2 * w // 3, h), grid_c, 1, cv2.LINE_AA)
            cv2.line(frame, (0, h // 3), (w, h // 3), grid_c, 1, cv2.LINE_AA)
            cv2.line(frame, (0, 2 * h // 3), (w, 2 * h // 3), grid_c, 1, cv2.LINE_AA)

        # 3. Center Crosshair
        if self.config.get("show_crosshair", True):
            style = self.config.get("crosshair_style", "tactical")
            self._draw_crosshair(frame, cx, cy, style, hud_color)

        # Extract telemetry fields
        sys_data = telemetry.get("system", {})
        flight_data = telemetry.get("flight", {})
        
        # 4. Top Header Bar
        # Left: Callsign & Live Badge
        live_blink = int(time.time() * 2) % 2 == 0
        live_color = accent_color if live_blink else (0, 180, 100)
        cv2.circle(frame, (35, 30), 5, live_color, -1, cv2.LINE_AA)
        self.draw_text_with_shadow(frame, "LIVE", (46, 34), 0.42, live_color, 2)
        unit_id = sys_data.get("unit_id", config.AIR_UNIT_ID)
        self.draw_text_with_shadow(frame, f"// {unit_id}", (95, 34), 0.40, (200, 200, 200), 1)

        # Center: Timestamp & Mission Time
        if self.config.get("show_timestamp", True):
            time_str = time.strftime("%Y-%m-%d  %H:%M:%S UTC", time.gmtime())
            met_str = f"MET: {sys_data.get('uptime_formatted', '00:00:00')}"
            self.draw_text_with_shadow(frame, f"{time_str}  [{met_str}]", (cx - 140, 34), 0.42, (255, 255, 255), 1)

        # Right: FPS & Resolution
        if self.config.get("show_fps", True):
            fps_val = self.measured_fps
            fps_txt = f"FPS: {fps_val:04.1f} | {w}x{h}"
            self.draw_text_with_shadow(frame, fps_txt, (w - 185, 34), 0.40, accent_color, 1)

        # 5. Gimbal Azimuth & Elevation Scales
        pan = flight_data.get("gimbal_pan", 0.0)
        tilt = flight_data.get("gimbal_tilt", 0.0)
        if self.config.get("show_gimbal_angles", True):
            self._draw_gimbal_scales(frame, w, h, pan, tilt, hud_color)

        # 6. Artificial Horizon / Dynamics
        pitch = flight_data.get("pitch_deg", 0.0)
        roll = flight_data.get("roll_deg", 0.0)
        if self.config.get("show_horizon", True):
            self._draw_artificial_horizon(frame, cx, cy, pitch, roll, hud_color)

        # 7. Bottom Left: Geolocation & Aerostat Dynamics
        if self.config.get("show_coordinates", True):
            lat = flight_data.get("latitude", 28.613939)
            lon = flight_data.get("longitude", 77.209021)
            alt = flight_data.get("altitude_m", 150.0)
            hdg = flight_data.get("heading_deg", 45.0)
            wind = flight_data.get("wind_speed_kts", 6.5)

            lat_str = f"LAT: {abs(lat):.6f}° {'N' if lat>=0 else 'S'}"
            lon_str = f"LON: {abs(lon):.6f}° {'E' if lon>=0 else 'W'}"
            alt_str = f"ALT: {alt:.1f}m AMSL | HDG: {hdg:05.1f}° | WND: {wind:.1f}kt"

            self.draw_text_with_shadow(frame, f"{lat_str}  {lon_str}", (30, h - 45), 0.40, hud_color, 1)
            self.draw_text_with_shadow(frame, alt_str, (30, h - 28), 0.38, (180, 220, 240), 1)

        # 8. Bottom Right: Air Unit Hardware Diagnostics
        if self.config.get("show_system_health", True):
            cpu = sys_data.get("cpu_percent", 0.0)
            temp = sys_data.get("cpu_temp_c", 40.0)
            ram = sys_data.get("ram_percent", 0.0)

            # Temp warning coloring
            t_color = warning_color if temp > 65.0 else accent_color
            cpu_color = warning_color if cpu > 80.0 else hud_color

            sys_str1 = f"CPU: {cpu:04.1f}%"
            sys_str2 = f"TEMP: {temp:04.1f}°C"
            sys_str3 = f"RAM: {ram:04.1f}%"

            self.draw_text_with_shadow(frame, f"{sys_str1} | {sys_str2} | {sys_str3}", (w - 265, h - 35), 0.40, t_color, 1)

        return frame
