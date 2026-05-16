"""
Phase 2 Test — Firebase init + Gemini API test.
Run from: ~/raspi-Grocehnn/
"""
import sys
sys.path.insert(0, '/home/pi/raspi-Grocehnn')

print("=" * 50)
print("  Phase 2: Firebase + Gemini Test")
print("=" * 50)

# ── Test 1: Internet check ───────────────────
print("\n[1] Internet connectivity...")
try:
    from services.network import check_internet
    ok = check_internet()
    if ok:
        print("  OK  Internet is reachable (HTTPS to google.com)")
    else:
        print("  FAIL  No internet!")
        sys.exit(1)
except Exception as e:
    print(f"  FAIL: {e}")
    sys.exit(1)

# ── Test 2: Firebase init ────────────────────
print("\n[2] Firebase initialization...")
try:
    from services import firebase_service
    firebase_service.initialize()
    print("  OK  Firebase Admin SDK initialized")
    print(f"      Firestore + Storage + RTDB connected")
except Exception as e:
    print(f"  FAIL: {e}")
    sys.exit(1)

# ── Test 3: Firebase heartbeat write ────────
print("\n[3] Writing heartbeat to RTDB...")
try:
    firebase_service.update_heartbeat(status="test")
    print("  OK  Heartbeat written to RTDB at /devices/raspi-scanner-01/")
except Exception as e:
    print(f"  FAIL: {e}")

# ── Test 4: Firestore test write ─────────────
print("\n[4] Test write to Firestore...")
try:
    from datetime import datetime, timezone
    test_data = {
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'test': True,
        'message': 'Phase 2 connectivity test',
        'device_id': 'raspi-scanner-01',
        'products': [],
        'product_count': 0,
        'image_url': '',
        'distance_cm': 0,
    }
    doc_id = firebase_service.save_detection(test_data)
    if doc_id:
        print(f"  OK  Firestore document created: {doc_id}")
    else:
        print("  FAIL  doc_id is None")
except Exception as e:
    print(f"  FAIL: {e}")

# ── Test 5: Gemini API ───────────────────────
print("\n[5] Gemini API test (no image — text only)...")
try:
    from google import genai
    from config.settings import GEMINI_API_KEY, GEMINI_MODEL
    client = genai.Client(api_key=GEMINI_API_KEY)
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents="Reply with exactly: OK"
    )
    reply = response.text.strip()
    print(f"  OK  Gemini responded: '{reply}'")
except Exception as e:
    print(f"  FAIL: {e}")
    sys.exit(1)

print("\n" + "=" * 50)
print("  PHASE 2 COMPLETE")
print("=" * 50)
