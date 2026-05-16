"""
Phase 1 Test — Verify all project modules import and config loads correctly.
Run from: ~/raspi-Grocehnn/
"""
import sys
import os
sys.path.insert(0, '/home/pi/raspi-Grocehnn')

print("=" * 50)
print("  Phase 1: Module + Config Check")
print("=" * 50)

# --- Config ---
try:
    from config.settings import (
        TRIG_PIN, ECHO_PIN, STATUS_LED_PIN, CAPTURE_LED_PIN,
        GEMINI_API_KEY, GEMINI_MODEL,
        FIREBASE_CRED_PATH, FIREBASE_STORAGE_BUCKET, FIREBASE_RTDB_URL,
        BUFFER_DIR, LOG_DIR, IMAGE_WIDTH, IMAGE_HEIGHT, JPEG_QUALITY,
        DEBOUNCE_HOLD_SEC, COOLDOWN_TIME_SEC, HEARTBEAT_INTERVAL_SEC,
    )
    print("\n[config/settings.py]")
    print(f"  GPIO Pins   : TRIG={TRIG_PIN}, ECHO={ECHO_PIN}, STATUS_LED={STATUS_LED_PIN}, CAP_LED={CAPTURE_LED_PIN}")
    print(f"  Camera      : {IMAGE_WIDTH}x{IMAGE_HEIGHT} @ quality {JPEG_QUALITY}")
    print(f"  Debounce    : hold={DEBOUNCE_HOLD_SEC}s, cooldown={COOLDOWN_TIME_SEC}s")
    print(f"  Heartbeat   : every {HEARTBEAT_INTERVAL_SEC}s")
    print(f"  Gemini model: {GEMINI_MODEL}")
    print(f"  API key     : {GEMINI_API_KEY[:8]}...")
    print(f"  Firebase    : {FIREBASE_STORAGE_BUCKET}")
    print(f"  RTDB URL    : {FIREBASE_RTDB_URL[:40]}...")
    print(f"  Cred file   : {FIREBASE_CRED_PATH}")
    print(f"  Cred exists : {os.path.exists(FIREBASE_CRED_PATH)}")
    print(f"  Buffer dir  : {BUFFER_DIR} (exists={BUFFER_DIR.exists()})")
    print(f"  Log dir     : {LOG_DIR} (exists={LOG_DIR.exists()})")
    print("  PASS")
except Exception as e:
    print(f"  FAIL: {e}")
    sys.exit(1)

# --- Core modules ---
print("\n[core modules]")
modules = [
    ("core.sensor",   "UltrasonicSensor"),
    ("core.camera",   "Camera"),
    ("core.detector", "ProductDetector"),
]
for mod, cls in modules:
    try:
        m = __import__(mod, fromlist=[cls])
        getattr(m, cls)
        print(f"  OK  {mod}.{cls}")
    except Exception as e:
        print(f"  FAIL {mod}: {e}")
        sys.exit(1)

# --- Services ---
print("\n[services]")
for mod in ["services.network", "services.firebase_service", "services.heartbeat"]:
    try:
        __import__(mod)
        print(f"  OK  {mod}")
    except Exception as e:
        print(f"  FAIL {mod}: {e}")
        sys.exit(1)

# --- Pipeline ---
print("\n[pipeline]")
for mod in ["pipeline.buffer_manager", "pipeline.processor", "pipeline.csv_logger"]:
    try:
        __import__(mod)
        print(f"  OK  {mod}")
    except Exception as e:
        print(f"  FAIL {mod}: {e}")
        sys.exit(1)

print("\n" + "=" * 50)
print("  ALL MODULES LOADED SUCCESSFULLY")
print("=" * 50)
