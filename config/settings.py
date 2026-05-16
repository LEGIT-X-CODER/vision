"""
settings.py — Central configuration for Raspi-Grocehnn IoT Product Scanner.

All hardware pins, timing constants, file paths, API settings, and
tunable parameters live here. Environment variables override defaults
where applicable.
"""

import os
from pathlib import Path

# ─────────────────────────────────────────────
# Project Root
# ─────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# ─────────────────────────────────────────────
# GPIO Pin Mapping  (gpiozero BCM numbering)
# Pi 5 does NOT support RPi.GPIO — use gpiozero
# ─────────────────────────────────────────────
TRIG_PIN = 23
ECHO_PIN = 24
STATUS_LED_PIN = 17
CAPTURE_LED_PIN = 27

# ─────────────────────────────────────────────
# Ultrasonic Sensor — HC-SR04
# ─────────────────────────────────────────────
USE_SENSOR = os.environ.get("USE_SENSOR", "False").lower() == "true"
BASELINE_SAMPLES = 20            # readings for calibration
THRESHOLD_DROP_CM = 2.0          # how far below baseline = product detected
DEBOUNCE_HOLD_SEC = 0.5          # must stay below threshold for this long
COOLDOWN_TIME_SEC = 3.0          # minimum gap between two triggers
SENSOR_POLL_INTERVAL = 0.05      # 50ms between distance checks

# ─────────────────────────────────────────────
# Camera — Picamera2  (Correction #8: 720p)
# ─────────────────────────────────────────────
IMAGE_WIDTH = 1280
IMAGE_HEIGHT = 720
JPEG_QUALITY = 70
CAMERA_WARMUP_SEC = 2.0
CAMERA_RESTART_DELAY = 2.0       # seconds to wait before camera restart

# ─────────────────────────────────────────────
# Gemini AI  (Correction #1: google-genai SDK)
# ─────────────────────────────────────────────
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "AIzaSyD_XiQHCwyQYBiYZWGFrtOYfMYFkvU4AHE")
GEMINI_MODEL = "gemini-2.5-flash"
GEMINI_MAX_RETRIES = 3
GEMINI_RETRY_BASE_DELAY = 2      # exponential backoff base (seconds)

# ─────────────────────────────────────────────
# Firebase
# ─────────────────────────────────────────────
FIREBASE_CRED_PATH = os.environ.get(
    "FIREBASE_CRED_PATH",
    str(PROJECT_ROOT / "firebase-credentials.json")
)
FIREBASE_STORAGE_BUCKET = os.environ.get(
    "FIREBASE_STORAGE_BUCKET",
    "grochenn-7662b.appspot.com"
)
FIREBASE_RTDB_URL = os.environ.get(
    "FIREBASE_RTDB_URL",
    "https://grochenn-7662b-default-rtdb.asia-southeast1.firebasedatabase.app"
)
FIREBASE_PROJECT_ID = "grochenn-7662b"

# ─────────────────────────────────────────────
# Device Identity
# ─────────────────────────────────────────────
DEVICE_ID = os.environ.get("DEVICE_ID", "raspi-scanner-01")

# ─────────────────────────────────────────────
# Heartbeat  (Correction #9)
# ─────────────────────────────────────────────
HEARTBEAT_INTERVAL_SEC = 30
STATUS_LED_BLINK_SEC = 0.5

# ─────────────────────────────────────────────
# Network  (Correction #10)
# ─────────────────────────────────────────────
NETWORK_CHECK_URL = "https://www.google.com"
NETWORK_CHECK_TIMEOUT = 5        # seconds
NETWORK_RETRY_INTERVAL = 10      # seconds between retries

# ─────────────────────────────────────────────
# Paths
# ─────────────────────────────────────────────
BUFFER_DIR = PROJECT_ROOT / "image_buffer"
LOG_DIR = PROJECT_ROOT / "logs"
CSV_LOG_FILE = LOG_DIR / "detections.csv"

# ─────────────────────────────────────────────
# Logging
# ─────────────────────────────────────────────
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
LOG_FILE = LOG_DIR / "scanner.log"

# ─────────────────────────────────────────────
# Ensure directories exist on import
# ─────────────────────────────────────────────
BUFFER_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)
