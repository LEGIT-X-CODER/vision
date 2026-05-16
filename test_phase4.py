"""
Phase 4 Test — Ultrasonic Sensor Test
Run from: ~/raspi-Grocehnn/
"""
import sys
import time
sys.path.insert(0, '/home/pi/raspi-Grocehnn')

print("=" * 50)
print("  Phase 4: Ultrasonic Sensor Test")
print("=" * 50)

try:
    from core.sensor import UltrasonicSensor
    sensor = UltrasonicSensor()
    sensor.initialize()
    print("  OK  Ultrasonic Sensor initialized")

    sensor.calibrate()
    print(f"  OK  Calibration done. Baseline: {sensor.baseline_cm:.1f} cm")
    print(f"      Threshold for trigger: {sensor.threshold_cm:.1f} cm")

    print("\n[!] Please place an object in front of the sensor to test trigger...")
    print("    Waiting up to 10 seconds for a trigger...")
    
    # We don't want to wait forever in a test script, so we modify the wait_for_trigger slightly
    # or just read raw distances
    start_time = time.time()
    triggered = False
    
    while time.time() - start_time < 10.0:
        dist = sensor._sensor.distance * 100
        sys.stdout.write(f"\r  Current distance: {dist:.1f} cm    ")
        sys.stdout.flush()
        if dist < sensor.threshold_cm:
            print(f"\n  OK  TRIGGER! Object detected at {dist:.1f} cm")
            triggered = True
            break
        time.sleep(0.1)
    
    print()
    if not triggered:
        print("  WARN  No object detected within 10 seconds")

    sensor.cleanup()

except Exception as e:
    print(f"  FAIL: {e}")
    sys.exit(1)

print("\n" + "=" * 50)
print("  PHASE 4 COMPLETE")
print("=" * 50)
