"""
firebase_service.py — Firebase Admin SDK integration.

Handles:
  • Firestore — save detection results as documents
  • Firebase Storage — upload images, get public URL
  • Realtime Database — heartbeat and latest detection updates

Correction #7: Single write per detection is fine for prototype.
               Batch updates can be added later when scaling.
"""

import logging
from datetime import datetime, timezone

import firebase_admin
from firebase_admin import credentials, firestore, db as rtdb

from config.settings import (
    FIREBASE_CRED_PATH,
    FIREBASE_RTDB_URL, DEVICE_ID,
)

logger = logging.getLogger(__name__)

# Module-level references (set after initialize)
_firestore_db = None
_storage_bucket = None
_initialized = False


def initialize():
    """Initialize the Firebase Admin SDK (once)."""
    global _firestore_db, _storage_bucket, _initialized

    if _initialized:
        logger.debug("Firebase already initialized")
        return

    try:
        cred = credentials.Certificate(FIREBASE_CRED_PATH)
        firebase_admin.initialize_app(cred, {
            'databaseURL': FIREBASE_RTDB_URL,
        })
        _firestore_db = firestore.client()
        _initialized = True
        logger.info("Firebase initialized successfully")

    except Exception as e:
        logger.error(f"Firebase init failed: {e}")
        raise


def upload_image(filepath, remote_name=None):
    """
    Skipped: Firebase Storage disabled per user request.
    """
    return None


def save_detection(detection_data):
    """
    Save a detection result to Firestore.

    Args:
        detection_data: dict with keys:
            - timestamp (str)
            - image_url (str)
            - distance_cm (float)
            - products (list[dict])
            - device_id (str)

    Returns:
        str: Firestore document ID, or None on failure.
    """
    if not _initialized:
        logger.error("Firebase not initialized")
        return None

    try:
        doc_ref = _firestore_db.collection('detections').add(detection_data)
        doc_id = doc_ref[1].id
        logger.info(f"Detection saved to Firestore: {doc_id}")
        return doc_id

    except Exception as e:
        logger.error(f"Firestore save failed: {e}")
        return None


def update_heartbeat(status="alive"):
    """
    Update the device heartbeat in Realtime Database.

    Writes to: /devices/{DEVICE_ID}/
    """
    if not _initialized:
        return

    try:
        ref = rtdb.reference(f"/devices/{DEVICE_ID}")
        ref.update({
            'status': status,
            'lastHeartbeat': datetime.now(timezone.utc).isoformat(),
            'deviceId': DEVICE_ID,
        })

    except Exception as e:
        logger.error(f"Heartbeat update failed: {e}")


def update_latest_detection(data):
    """
    Update the latest detection in Realtime Database for real-time dashboard.

    Writes to: /devices/{DEVICE_ID}/latestDetection/
    """
    if not _initialized:
        return

    try:
        ref = rtdb.reference(f"/devices/{DEVICE_ID}/latestDetection")
        ref.set({
            'timestamp': data.get('timestamp', ''),
            'productCount': len(data.get('products', [])),
            'productNames': [p.get('name', '') for p in data.get('products', [])],
            'imageUrl': data.get('image_url', ''),
        })

    except Exception as e:
        logger.error(f"Latest detection update failed: {e}")
