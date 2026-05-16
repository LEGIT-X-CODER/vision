"""
camera.py — Raspberry Pi Camera Module driver via picamera2.

Correction #6: Initialize once, auto-restart on error.
Correction #8: 1280×720 at JPEG quality 70 (saves RAM on 1GB Pi).

Uses picamera2 (libcamera stack) — the standard camera API on
Raspberry Pi OS Bookworm for Pi 5.
"""

import time
import logging

try:
    from picamera2 import Picamera2
    HAS_CAMERA = True
except ImportError:
    HAS_CAMERA = False

from config.settings import (
    IMAGE_WIDTH, IMAGE_HEIGHT, JPEG_QUALITY,
    CAMERA_WARMUP_SEC, CAMERA_RESTART_DELAY,
    CAPTURE_LED_PIN,
)

logger = logging.getLogger(__name__)

# Capture LED (gpiozero)
try:
    from gpiozero import LED
    _capture_led = LED(CAPTURE_LED_PIN)
except ImportError:
    _capture_led = None


class Camera:
    """Pi Camera wrapper — long-lived instance with auto-restart on error."""

    def __init__(self):
        self._camera = None
        self._initialized = False

    def initialize(self):
        """Create and start the Picamera2 instance."""
        if not HAS_CAMERA:
            logger.warning("picamera2 not available — running in simulation mode")
            self._initialized = True
            return

        try:
            self._camera = Picamera2()
            config = self._camera.create_still_configuration(
                main={"size": (IMAGE_WIDTH, IMAGE_HEIGHT)}
            )
            self._camera.configure(config)
            self._camera.start()
            time.sleep(CAMERA_WARMUP_SEC)
            self._initialized = True
            logger.info(f"Camera initialized: {IMAGE_WIDTH}x{IMAGE_HEIGHT}")
        except Exception as e:
            logger.error(f"Camera init failed: {e}")
            self._initialized = False
            raise

    def capture(self, filepath):
        """
        Capture a JPEG image to the given filepath.

        Toggles the capture LED during the operation.
        Auto-restarts camera if capture fails.

        Args:
            filepath: Path to save the JPEG image.

        Returns:
            str: The filepath of the saved image.
        """
        if not self._initialized:
            raise RuntimeError("Camera not initialized. Call initialize() first.")

        # Turn on capture LED
        if _capture_led:
            _capture_led.on()

        try:
            if HAS_CAMERA and self._camera:
                self._camera.capture_file(str(filepath))
            else:
                # Simulation: create a small placeholder file
                with open(filepath, 'wb') as f:
                    f.write(b'\xff\xd8\xff\xe0')  # JPEG magic bytes
                logger.debug("Simulation: created placeholder image")

            logger.info(f"Image captured: {filepath}")
            return str(filepath)

        except Exception as e:
            logger.error(f"Capture failed: {e} — attempting camera restart")
            self._restart()
            # Retry once after restart
            try:
                if HAS_CAMERA and self._camera:
                    self._camera.capture_file(str(filepath))
                logger.info(f"Image captured after restart: {filepath}")
                return str(filepath)
            except Exception as e2:
                logger.error(f"Capture failed after restart: {e2}")
                raise

        finally:
            # Turn off capture LED
            if _capture_led:
                _capture_led.off()

    def _restart(self):
        """Close and reinitialize the camera."""
        logger.warning("Restarting camera...")
        try:
            if self._camera:
                self._camera.stop()
                self._camera.close()
        except Exception:
            pass  # best-effort cleanup

        self._camera = None
        self._initialized = False
        time.sleep(CAMERA_RESTART_DELAY)

        try:
            self.initialize()
            logger.info("Camera restarted successfully")
        except Exception as e:
            logger.error(f"Camera restart failed: {e}")

    def cleanup(self):
        """Stop and release the camera."""
        if self._camera:
            try:
                self._camera.stop()
                self._camera.close()
            except Exception:
                pass
            self._camera = None
            self._initialized = False
            logger.info("Camera cleaned up")
