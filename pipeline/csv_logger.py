"""
csv_logger.py — CSV debug log for all detections.

Correction #3: CSV is a secondary debug log, NOT the source of truth.
The buffer folder (image_buffer/) with JSON sidecars is the primary
source of truth for crash recovery.

CSV is useful for:
  • Quick human review of detection history
  • Excel/sheet import for analysis
  • Debug trail
"""

import csv
import logging
from pathlib import Path

from config.settings import CSV_LOG_FILE

logger = logging.getLogger(__name__)

# CSV columns
FIELDNAMES = [
    'timestamp',
    'image_file',
    'distance_cm',
    'products_detected',
    'product_names',
    'firebase_doc_id',
    'status',
]

# Track whether header has been written
_header_written = False


def _ensure_header():
    """Write CSV header if the file doesn't exist or is empty."""
    global _header_written
    if _header_written:
        return

    path = Path(CSV_LOG_FILE)
    write_header = not path.exists() or path.stat().st_size == 0

    if write_header:
        with open(path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
            writer.writeheader()

    _header_written = True


def log_detection(timestamp, image_file, distance_cm, products_detected,
                  product_names, firebase_doc_id, status):
    """
    Append a detection entry to the CSV log.

    Args:
        timestamp: ISO 8601 timestamp string.
        image_file: Filename of the captured image.
        distance_cm: Ultrasonic distance that triggered capture.
        products_detected: Number of products detected.
        product_names: List of product name strings.
        firebase_doc_id: Firestore document ID.
        status: "success" or error description.
    """
    _ensure_header()

    row = {
        'timestamp': timestamp,
        'image_file': image_file,
        'distance_cm': distance_cm,
        'products_detected': products_detected,
        'product_names': '; '.join(product_names) if product_names else '',
        'firebase_doc_id': firebase_doc_id,
        'status': status,
    }

    try:
        with open(CSV_LOG_FILE, 'a', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
            writer.writerow(row)
        logger.debug(f"CSV logged: {image_file} ({status})")

    except Exception as e:
        logger.error(f"CSV log failed: {e}")
