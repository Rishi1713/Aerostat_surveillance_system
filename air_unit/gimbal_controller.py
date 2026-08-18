"""
Aerostat Surveillance System - Gimbal Pan/Tilt Controller
Supports hardware PWM (pigpio, RPi.GPIO) and simulated software mode for cross-platform execution.
Includes smooth slew-rate motion profiling, travel safety limits, and automated patrol sweep.
"""
import time
import math
import threading
import logging
from . import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("GimbalController")

class GimbalController:
    def __init__(self):
        # Current and Target Angles (Degrees)
        self.current_pan = config.PAN_DEFAULT_ANGLE
        self.current_tilt = config.TILT_DEFAULT_ANGLE
        self.target_pan = config.PAN_DEFAULT_ANGLE
        self.target_tilt = config.TILT_DEFAULT_ANGLE

        # Motion Parameters
        self.slew_speed = 45.0  # Degrees per second
        self.is_moving = False
        
        # Patrol / Auto-Sweep State
        self.is_sweeping = False
        self.sweep_min = -60.0
        self.sweep_max = 60.0
        self.sweep_direction = 1  # 1 for right, -1 for left
        self.sweep_speed = 15.0   # deg/sec

        # Hardware backend state
        self.backend = "SIMULATION"
        self.pi_gpio = None
        self.pigpio_pi = None

        self._init_hardware()

        # Start motion update thread
        self.running = True
        self.lock = threading.Lock()
        self.motion_thread = threading.Thread(target=self._motion_loop, daemon=True)
        self.motion_thread.start()

    def _init_hardware(self):
        """Initialize Pi hardware PWM if available, or fallback to simulation."""
        # Attempt 1: pigpio (Best for jitter-free servo PWM on Raspberry Pi)
        try:
            import pigpio
            self.pigpio_pi = pigpio.pi()
            if self.pigpio_pi.connected:
                self.backend = "PIGPIO"
                logger.info("Gimbal initialized with pigpio hardware PWM.")
                self._update_hardware_pwm(self.current_pan, self.current_tilt)
                return
            else:
                logger.warning("pigpio daemon not running. Checking other GPIO libraries...")
        except ImportError:
            pass
        except Exception as e:
            logger.warning(f"pigpio initialization error: {e}")

        # Attempt 2: RPi.GPIO
        try:
            import RPi.GPIO as GPIO
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)
            GPIO.setup(config.PAN_SERVO_PIN, GPIO.OUT)
            GPIO.setup(config.TILT_SERVO_PIN, GPIO.OUT)
            
            self.pan_pwm = GPIO.PWM(config.PAN_SERVO_PIN, config.PWM_FREQUENCY)
            self.tilt_pwm = GPIO.PWM(config.TILT_SERVO_PIN, config.PWM_FREQUENCY)
            self.pan_pwm.start(0)
            self.tilt_pwm.start(0)
            
            self.backend = "RPI_GPIO"
            logger.info("Gimbal initialized with RPi.GPIO software PWM.")
            self._update_hardware_pwm(self.current_pan, self.current_tilt)
            return
        except (ImportError, RuntimeError):
            pass
        except Exception as e:
            logger.warning(f"RPi.GPIO initialization error: {e}")

        # Fallback: Simulation Mode
        self.backend = "SIMULATION"
        logger.info("Running in SIMULATION MODE for Gimbal Pan/Tilt (Hardware PWM disabled).")

    def _angle_to_pulse_us(self, angle: float, min_angle: float, max_angle: float) -> int:
        """Convert degree angle to PWM pulse width in microseconds (500us - 2500us)."""
        ratio = (angle - min_angle) / (max_angle - min_angle)
        pulse = config.SERVO_MIN_PULSE_US + ratio * (config.SERVO_MAX_PULSE_US - config.SERVO_MIN_PULSE_US)
        return int(max(config.SERVO_MIN_PULSE_US, min(config.SERVO_MAX_PULSE_US, pulse)))

    def _angle_to_duty_cycle(self, angle: float, min_angle: float, max_angle: float) -> float:
        """Convert degree angle to RPi.GPIO duty cycle percentage (2.5% - 12.5%)."""
        pulse_us = self._angle_to_pulse_us(angle, min_angle, max_angle)
        # 50Hz = 20,000us period
        duty = (pulse_us / 20000.0) * 100.0
        return round(duty, 2)

    def _update_hardware_pwm(self, pan: float, tilt: float):
        """Send pulse signals to physical servos."""
        if self.backend == "PIGPIO" and self.pigpio_pi and self.pigpio_pi.connected:
            pan_us = self._angle_to_pulse_us(pan, config.PAN_MIN_ANGLE, config.PAN_MAX_ANGLE)
            tilt_us = self._angle_to_pulse_us(tilt, config.TILT_MIN_ANGLE, config.TILT_MAX_ANGLE)
            self.pigpio_pi.set_servo_pulsewidth(config.PAN_SERVO_PIN, pan_us)
            self.pigpio_pi.set_servo_pulsewidth(config.TILT_SERVO_PIN, tilt_us)
        
        elif self.backend == "RPI_GPIO" and hasattr(self, "pan_pwm"):
            pan_duty = self._angle_to_duty_cycle(pan, config.PAN_MIN_ANGLE, config.PAN_MAX_ANGLE)
            tilt_duty = self._angle_to_duty_cycle(tilt, config.TILT_MIN_ANGLE, config.TILT_MAX_ANGLE)
            self.pan_pwm.ChangeDutyCycle(pan_duty)
            self.tilt_pwm.ChangeDutyCycle(tilt_duty)

    def set_target(self, pan: float, tilt: float):
        """Set target pan and tilt angles in degrees with safety bounding."""
        with self.lock:
            self.is_sweeping = False
            self.target_pan = max(config.PAN_MIN_ANGLE, min(config.PAN_MAX_ANGLE, float(pan)))
            self.target_tilt = max(config.TILT_MIN_ANGLE, min(config.TILT_MAX_ANGLE, float(tilt)))

    def move_relative(self, delta_pan: float, delta_tilt: float):
        """Nudge pan and tilt by delta degrees."""
        with self.lock:
            self.is_sweeping = False
            new_pan = self.target_pan + float(delta_pan)
            new_tilt = self.target_tilt + float(delta_tilt)
            self.target_pan = max(config.PAN_MIN_ANGLE, min(config.PAN_MAX_ANGLE, new_pan))
            self.target_tilt = max(config.TILT_MIN_ANGLE, min(config.TILT_MAX_ANGLE, new_tilt))

    def center(self):
        """Instantly set target back to center orientation."""
        self.set_target(config.PAN_DEFAULT_ANGLE, config.TILT_DEFAULT_ANGLE)

    def look_preset(self, preset_name: str):
        """Move gimbal to predefined tactical look angles."""
        presets = {
            "center": (0.0, 0.0),
            "down": (0.0, 45.0),       # Nadir (Straight Down)
            "horizon": (0.0, -10.0),   # Level Horizon
            "left_45": (-45.0, 15.0),
            "right_45": (45.0, 15.0),
            "rear": (90.0, 0.0),
        }
        if preset_name in presets:
            pan, tilt = presets[preset_name]
            self.set_target(pan, tilt)

    def start_sweep(self, min_pan: float = -60.0, max_pan: float = 60.0, speed: float = 15.0):
        """Activate autonomous panoramic patrol / sweep mode."""
        with self.lock:
            self.sweep_min = max(config.PAN_MIN_ANGLE, min_pan)
            self.sweep_max = min(config.PAN_MAX_ANGLE, max_pan)
            self.sweep_speed = max(2.0, min(50.0, speed))
            self.is_sweeping = True

    def stop_sweep(self):
        """Stop automated sweep and hold current position."""
        with self.lock:
            self.is_sweeping = False
            self.target_pan = self.current_pan
            self.target_tilt = self.current_tilt

    def set_slew_speed(self, speed: float):
        """Configure transition speed in degrees per second."""
        with self.lock:
            self.slew_speed = max(5.0, min(180.0, float(speed)))

    def _motion_loop(self):
        """Smooth interpolation thread running at 50Hz for jitter-free servo motion."""
        dt = config.GIMBAL_UPDATE_INTERVAL
        while self.running:
            start_t = time.time()

            with self.lock:
                # Handle Auto-Sweep logic
                if self.is_sweeping:
                    step = self.sweep_speed * dt * self.sweep_direction
                    self.target_pan += step
                    if self.target_pan >= self.sweep_max:
                        self.target_pan = self.sweep_max
                        self.sweep_direction = -1
                    elif self.target_pan <= self.sweep_min:
                        self.target_pan = self.sweep_min
                        self.sweep_direction = 1

                # Interpolate Pan
                pan_err = self.target_pan - self.current_pan
                max_step = self.slew_speed * dt
                if abs(pan_err) <= max_step:
                    self.current_pan = self.target_pan
                else:
                    self.current_pan += math.copysign(max_step, pan_err)

                # Interpolate Tilt
                tilt_err = self.target_tilt - self.current_tilt
                if abs(tilt_err) <= max_step:
                    self.current_tilt = self.target_tilt
                else:
                    self.current_tilt += math.copysign(max_step, tilt_err)

                self.is_moving = (abs(pan_err) > 0.05 or abs(tilt_err) > 0.05 or self.is_sweeping)
                curr_p = self.current_pan
                curr_t = self.current_tilt

            # Update hardware output
            self._update_hardware_pwm(curr_p, curr_t)

            # Maintain steady loop timing
            elapsed = time.time() - start_t
            sleep_t = max(0.001, dt - elapsed)
            time.sleep(sleep_t)

    def get_status(self) -> dict:
        """Return real-time gimbal state."""
        with self.lock:
            return {
                "pan": round(self.current_pan, 1),
                "tilt": round(self.current_tilt, 1),
                "target_pan": round(self.target_pan, 1),
                "target_tilt": round(self.target_tilt, 1),
                "is_moving": self.is_moving,
                "is_sweeping": self.is_sweeping,
                "slew_speed": self.slew_speed,
                "backend": self.backend,
                "limits": {
                    "pan_min": config.PAN_MIN_ANGLE,
                    "pan_max": config.PAN_MAX_ANGLE,
                    "tilt_min": config.TILT_MIN_ANGLE,
                    "tilt_max": config.TILT_MAX_ANGLE
                }
            }

    def cleanup(self):
        """Release hardware pins and stop background thread."""
        self.running = False
        if self.motion_thread.is_alive():
            self.motion_thread.join(timeout=0.5)

        if self.backend == "PIGPIO" and self.pigpio_pi:
            try:
                self.pigpio_pi.set_servo_pulsewidth(config.PAN_SERVO_PIN, 0)
                self.pigpio_pi.set_servo_pulsewidth(config.TILT_SERVO_PIN, 0)
                self.pigpio_pi.stop()
            except Exception:
                pass
        elif self.backend == "RPI_GPIO":
            try:
                import RPi.GPIO as GPIO
                if hasattr(self, "pan_pwm"):
                    self.pan_pwm.stop()
                if hasattr(self, "tilt_pwm"):
                    self.tilt_pwm.stop()
                GPIO.cleanup([config.PAN_SERVO_PIN, config.TILT_SERVO_PIN])
            except Exception:
                pass
        logger.info("Gimbal controller shut down cleanly.")
