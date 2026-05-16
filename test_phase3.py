"""
Phase 3 Test — Camera capture + Gemini Vision product detection.
Run from: ~/raspi-Grocehnn/
"""
import sys
import os
sys.path.insert(0, '/home/pi/raspi-Grocehnn')

print("=" * 50)
print("  Phase 3: Camera + Gemini Vision Test")
print("=" * 50)

# ── Test 1: Camera capture ───────────────────
print("\n[1] Camera capture test...")
test_image_path = "/home/pi/raspi-Grocehnn/image_buffer/test_capture.jpg"

try:
    from core.camera import Camera
    cam = Camera()
    cam.initialize()
    print("  OK  Camera initialized (1280x720)")

    cam.capture(test_image_path)
    size_kb = os.path.getsize(test_image_path) / 1024
    print(f"  OK  Image captured: {test_image_path}")
    print(f"      File size: {size_kb:.1f} KB")

    if size_kb < 1:
        print("  WARN  Image is very small — camera might be in simulation mode")
    else:
        print("  OK  Real image captured from Pi Camera")

    cam.cleanup()

except Exception as e:
    print(f"  FAIL: {e}")
    sys.exit(1)

# ── Test 2: Gemini Vision ────────────────────
print("\n[2] Gemini Vision detection on captured image...")
try:
    from core.detector import ProductDetector
    detector = ProductDetector()
    products = detector.detect(test_image_path)

    print(f"  OK  Gemini responded with {len(products)} product(s)")

    if products:
        print("\n  Detected products:")
        for i, p in enumerate(products, 1):
            print(f"    [{i}] {p.get('name','?')} | brand={p.get('brand','?')} | "
                  f"type={p.get('product_type','?')} | qty={p.get('estimated_quantity','?')} | "
                  f"confidence={p.get('confidence','?')}")
    else:
        print("  NOTE  No products detected — try placing a product in front of the camera")

except Exception as e:
    print(f"  FAIL: {e}")
    sys.exit(1)

# ── Test 3: Upload test image to Firebase Storage ──
print("\n[3] Uploading test image to Firebase Storage...")
try:
    from services import firebase_service
    firebase_service.initialize()
    url = firebase_service.upload_image(test_image_path, remote_name="detections/test_capture.jpg")
    if url:
        print(f"  OK  Uploaded! Public URL:")
        print(f"      {url}")
    else:
        print("  FAIL  No URL returned")
except Exception as e:
    print(f"  FAIL: {e}")

# ── Cleanup ──────────────────────────────────
print("\n[4] Cleaning up test image from buffer...")
try:
    if os.path.exists(test_image_path):
        os.remove(test_image_path)
        print("  OK  Test image removed from buffer")
except Exception as e:
    print(f"  WARN  Cleanup: {e}")

print("\n" + "=" * 50)
print("  PHASE 3 COMPLETE")
print("=" * 50)
