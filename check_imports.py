"""Run via: python ssh_run.py python3 /tmp/check_imports.py"""
import sys

checks = [
    ("google-genai",    "from google import genai"),
    ("firebase-admin",  "import firebase_admin"),
    ("requests",        "import requests"),
    ("gpiozero",        "import gpiozero"),
    ("picamera2",       "from picamera2 import Picamera2"),
    ("queue (stdlib)",  "import queue"),
    ("pathlib (stdlib)","from pathlib import Path"),
]

all_ok = True
for name, stmt in checks:
    try:
        exec(stmt)
        print(f"  OK  {name}")
    except ImportError as e:
        print(f"  FAIL {name}: {e}")
        all_ok = False

print()
print("ALL OK" if all_ok else "SOME MISSING — install required")
sys.exit(0 if all_ok else 1)
