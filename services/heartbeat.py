"""
heartbeat.py — Status LED blinker and Firebase RTDB heartbeat.

Correction #9: Two daemon threads:
  1. Status LED — blinks continuously to show device is alive
  2. Heartbeat — updates RTDB every 30s with status + timestamp

On shutdown → sets device status to "offline".
"""

import time
import logging
import threading

try:
    from gpiozero import LED
    HAS_GPIO = True
except ImportError:
    HAS_GPIO = False

from config.settings import STATUS_LED_PIN, STATUS_LED_BLINK_SEC, HEARTBEAT_INTERVAL_SEC
from services import firebase_service

logger = logging.getLogger(__name__)

# Module-level control
_running = False
_led_thread = None
_heartbeat_thread = None
_status_led = None


def start():
    """Start the LED blinker and heartbeat threads."""
    global _running, _led_thread, _heartbeat_thread, _status_led
    _running = True

    # Initialize status LED
    if HAS_GPIO:
        try:
            _status_led = LED(STATUS_LED_PIN)
        except Exception as e:
            logger.warning(f"Could not init status LED: {e}")
            _status_led = None

    # LED blinker thread
    _led_thread = threading.Thread(target=_blink_loop, daemon=True, name="StatusLED")
    _led_thread.start()

    # Heartbeat thread
    _heartbeat_thread = threading.Thread(target=_heartbeat_loop, daemon=True, name="Heartbeat")
    _heartbeat_thread.start()

    logger.info("Heartbeat service started")


def stop():
    """Stop both threads and mark device offline."""
    global _running
    _running = False

    # Turn off LED
    if _status_led:
        try:
            _status_led.off()
        except Exception:
            pass

    # Mark device offline in RTDB
    try:
        firebase_service.update_heartbeat(status="offline")
        logger.info("Device marked offline")
    except Exception as e:
        logger.warning(f"Could not mark offline: {e}")


def _blink_loop():
    """Continuously blink the status LED."""
    while _running:
        if _status_led:
            try:
                _status_led.on()
                time.sleep(STATUS_LED_BLINK_SEC)
                _status_led.off()
                time.sleep(STATUS_LED_BLINK_SEC)
            except Exception:
                time.sleep(1)
        else:
            time.sleep(1)  # no LED available


def _heartbeat_loop():
    """Push heartbeat to Firebase RTDB every HEARTBEAT_INTERVAL_SEC."""
    while _running:
        try:
            firebase_service.update_heartbeat(status="alive")
            logger.debug("Heartbeat sent")
        except Exception as e:
            logger.warning(f"Heartbeat failed: {e}")

        time.sleep(HEARTBEAT_INTERVAL_SEC)
