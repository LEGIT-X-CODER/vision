"""
main.py — Entry point for Raspi-Grocehnn IoT Product Scanner.

Orchestrates all subsystems in phased startup:
  Phase 0: Setup logging, wait for internet
  Phase 1: Initialize hardware (camera + sensor calibration)
  Phase 2: Initialize Firebase services
  Phase 3: Recover buffer from previous crash
  Phase 4: Start background threads (heartbeat + processor)
  Phase 5: Run detection loop (blocks on ultrasonic trigger)

Graceful shutdown on SIGINT (Ctrl+C) or SIGTERM.
"""

import sys
import signal
import logging
import time
from pathlib import Path

from config.settings import LOG_FORMAT, LOG_LEVEL, LOG_FILE, DEVICE_ID

# ─────────────────────────────────────────────
# Setup logging FIRST
# ─────────────────────────────────────────────
def setup_logging():
    """Configure logging to both console and file."""
    root = logging.getLogger()
    root.setLevel(getattr(logging, LOG_LEVEL.upper(), logging.INFO))

    formatter = logging.Formatter(LOG_FORMAT)

    # Console handler
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    root.addHandler(console)

    # File handler
    try:
        file_handler = logging.FileHandler(str(LOG_FILE))
        file_handler.setFormatter(formatter)
        root.addHandler(file_handler)
    except Exception as e:
        print(f"Warning: Could not create log file: {e}")


# ─────────────────────────────────────────────
# Shutdown flag
# ─────────────────────────────────────────────
_running = True
logger = None


def _signal_handler(signum, frame):
    """Handle SIGINT/SIGTERM for graceful shutdown."""
    global _running
    sig_name = signal.Signals(signum).name
    if logger:
        logger.info(f"Received {sig_name} — shutting down...")
    _running = False


def main():
    global _running, logger

    setup_logging()
    logger = logging.getLogger("main")

    logger.info("=" * 60)
    logger.info(f"  Raspi-Grocehnn IoT Product Scanner")
    logger.info(f"  Device: {DEVICE_ID}")
    logger.info("=" * 60)

    # Register signal handlers
    signal.signal(signal.SIGINT, _signal_handler)
    signal.signal(signal.SIGTERM, _signal_handler)

    # ── Phase 0: Wait for internet ───────────
    logger.info("[Phase 0] Checking internet connectivity...")
    from services.network import wait_for_internet
    wait_for_internet()

    # ── Phase 1: Initialize hardware ─────────
    logger.info("[Phase 1] Initializing hardware...")

    from core.camera import Camera
    from core.sensor import UltrasonicSensor

    camera = Camera()
    sensor = UltrasonicSensor()

    try:
        camera.initialize()
    except Exception as e:
        logger.error(f"Camera init failed: {e}")
        logger.warning("Continuing without camera — captures will be simulated")

    from config.settings import USE_SENSOR
    
    if USE_SENSOR:
        try:
            sensor.initialize()
            sensor.calibrate()
            sensor_active = True
        except Exception as e:
            logger.error(f"Sensor init/calibration failed: {e}")
            logger.warning("Continuing without ultrasonic sensor — captures will trigger every 15 seconds")
            sensor_active = False
    else:
        logger.info("Ultrasonic sensor disabled via config. Captures will trigger every 15 seconds.")
        sensor_active = False

    # ── Phase 2: Initialize Firebase ─────────
    logger.info("[Phase 2] Initializing Firebase...")

    from services import firebase_service
    try:
        firebase_service.initialize()
    except Exception as e:
        logger.error(f"Firebase init failed: {e}")
        logger.error("Cannot continue without Firebase. Exiting.")
        sys.exit(1)

    # ── Phase 3: Recover buffer ──────────────
    logger.info("[Phase 3] Recovering buffer from previous session...")

    from pipeline import buffer_manager
    recovered = buffer_manager.recover()
    if recovered > 0:
        logger.info(f"Recovered {recovered} pending entries from buffer")

    # ── Phase 4: Start background threads ────
    logger.info("[Phase 4] Starting background services...")

    from services import heartbeat
    from pipeline import processor

    heartbeat.start()
    processor.start()

    # ── Phase 5: Detection loop ──────────────
    logger.info("[Phase 5] Entering detection loop...")
    if sensor_active:
        logger.info(
            f"Baseline: {sensor.baseline_cm:.1f}cm | "
            f"Threshold: {sensor.threshold_cm:.1f}cm | "
            f"Ready to scan products!"
        )
    else:
        logger.info("Ready to scan products! (Timer mode)")

    detection_count = 0

    while _running:
        try:
            # This blocks until a valid trigger occurs
            if sensor_active:
                distance = sensor.wait_for_trigger()
            else:
                time.sleep(15)
                distance = 10.0  # Mock distance

            if not _running:
                break

            detection_count += 1
            logger.info(f"── Detection #{detection_count} ──")

            # Create buffer entry (sidecar with metadata)
            image_path, sidecar_path, entry_id = buffer_manager.create_buffer_entry(distance)

            # Capture image to the buffer path
            try:
                camera.capture(str(image_path))
            except Exception as e:
                logger.error(f"Capture failed: {e}")
                buffer_manager.mark_error(str(sidecar_path), f"Capture failed: {e}")
                continue

            # Enqueue for async processing
            buffer_manager.enqueue(str(image_path), str(sidecar_path))
            logger.info(
                f"Queued: {entry_id} | distance={distance:.1f}cm | "
                f"queue_size={buffer_manager.get_queue_size()}"
            )

        except Exception as e:
            if _running:
                logger.error(f"Detection loop error: {e}")
                time.sleep(1)  # prevent tight error loop

    # ── Shutdown ─────────────────────────────
    logger.info("Shutting down...")

    processor.stop()
    heartbeat.stop()
    camera.cleanup()
    sensor.cleanup()

    logger.info(f"Total detections this session: {detection_count}")
    logger.info("Goodbye!")


if __name__ == "__main__":
    main()
