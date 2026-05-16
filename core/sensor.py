"""
sensor.py — HC-SR04 ultrasonic sensor driver with debounce and cooldown.

Uses gpiozero (Pi 5 compatible — RPi.GPIO does NOT work on Pi 5).

Correction #2:
  • Distance must stay below threshold for DEBOUNCE_HOLD_SEC (0.5s)
  • Minimum COOLDOWN_TIME_SEC (3s) between consecutive triggers
  • Prevents spam captures: 1 product ≠ 10 images
"""

import time
import logging
from collections import Counter

try:
    from gpiozero import DistanceSensor
    HAS_GPIO = True
except ImportError:
    HAS_GPIO = False

from config.settings import (
    TRIG_PIN, ECHO_PIN,
    BASELINE_SAMPLES, THRESHOLD_DROP_CM,
    DEBOUNCE_HOLD_SEC, COOLDOWN_TIME_SEC,
    SENSOR_POLL_INTERVAL,
)

logger = logging.getLogger(__name__)


class UltrasonicSensor:
    """HC-SR04 driver with calibration, debounce, and cooldown."""

    def __init__(self):
        self.baseline_cm = None
        self.threshold_cm = None
        self._sensor = None
        self._last_trigger_time = 0.0

    def initialize(self):
        """Create the gpiozero DistanceSensor instance."""
        if not HAS_GPIO:
            logger.warning("gpiozero not available — running in simulation mode")
            return

        self._sensor = DistanceSensor(
            echo=ECHO_PIN,
            trigger=TRIG_PIN,
            max_distance=4.0,       # 4 metres max range
            queue_len=3,            # internal smoothing
        )
        logger.info(f"Ultrasonic sensor initialized (TRIG={TRIG_PIN}, ECHO={ECHO_PIN})")

    def read_distance_cm(self):
        """Single distance reading in centimetres."""
        if not HAS_GPIO or self._sensor is None:
            # Simulation: return a fake baseline-ish value
            return 20.0

        return self._sensor.distance * 100  # gpiozero returns metres

    def calibrate(self):
        """
        Take BASELINE_SAMPLES readings, use the statistical mode as baseline.
        Threshold = baseline - THRESHOLD_DROP_CM.
        """
        logger.info(f"Calibrating ultrasonic sensor ({BASELINE_SAMPLES} samples)...")
        readings = []
        for i in range(BASELINE_SAMPLES):
            d = round(self.read_distance_cm(), 1)
            readings.append(d)
            time.sleep(0.1)

        # Statistical mode (most common rounded value)
        counter = Counter(readings)
        self.baseline_cm = counter.most_common(1)[0][0]
        self.threshold_cm = self.baseline_cm - THRESHOLD_DROP_CM

        logger.info(
            f"Calibration complete: baseline={self.baseline_cm:.1f}cm, "
            f"threshold={self.threshold_cm:.1f}cm"
        )
        logger.debug(f"Readings: {readings}")
        return self.baseline_cm

    def wait_for_trigger(self):
        """
        Blocking call — returns only when a valid product detection occurs.

        Detection requires:
          1. Distance below threshold for >= DEBOUNCE_HOLD_SEC continuously
          2. Cooldown period from last trigger has elapsed

        Returns:
            float: the measured distance that triggered detection (cm)
        """
        if self.threshold_cm is None:
            raise RuntimeError("Sensor not calibrated. Call calibrate() first.")

        logger.debug("Waiting for product trigger...")

        below_since = None  # timestamp when distance first dropped below threshold

        while True:
            distance = self.read_distance_cm()
            now = time.time()

            if distance < self.threshold_cm:
                # Distance is below threshold
                if below_since is None:
                    below_since = now  # start the hold timer

                held_for = now - below_since

                if held_for >= DEBOUNCE_HOLD_SEC:
                    # Check cooldown from last trigger
                    since_last = now - self._last_trigger_time
                    if since_last >= COOLDOWN_TIME_SEC:
                        # ✅ Valid trigger
                        self._last_trigger_time = now
                        below_since = None
                        logger.info(
                            f"TRIGGER: distance={distance:.1f}cm "
                            f"(threshold={self.threshold_cm:.1f}cm, "
                            f"held={held_for:.2f}s)"
                        )
                        return distance
                    else:
                        # Still in cooldown — reset and keep waiting
                        logger.debug(
                            f"Cooldown active ({since_last:.1f}s / "
                            f"{COOLDOWN_TIME_SEC}s)"
                        )
                        below_since = None
            else:
                # Distance back above threshold — reset hold timer
                below_since = None

            time.sleep(SENSOR_POLL_INTERVAL)

    def cleanup(self):
        """Release GPIO resources."""
        if self._sensor:
            self._sensor.close()
            logger.info("Ultrasonic sensor cleaned up")
