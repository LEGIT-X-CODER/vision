"""
buffer_manager.py — Buffer folder as source of truth + queue recovery.

Correction #3: Buffer folder = primary source of truth, CSV = secondary debug log.
Correction #4: Uses queue.Queue() for thread-safe producer/consumer.

Design:
  • Each captured image → saved to image_buffer/ with UUID filename
  • Each image gets a .json sidecar with metadata (timestamp, distance, status)
  • queue.Queue feeds the processor thread (producer/consumer pattern)
  • On startup → recover() scans buffer for unprocessed items → re-queues them
  • After successful processing → sidecar marked "done" + files cleaned up
"""

import json
import uuid
import logging
from datetime import datetime, timezone
from pathlib import Path
from queue import Queue

from config.settings import BUFFER_DIR

logger = logging.getLogger(__name__)

# Thread-safe queue (Correction #4)
buffer_queue = Queue()


def create_buffer_entry(distance_cm):
    """
    Create a new buffer entry: generate a UUID filename and write the
    JSON sidecar with initial metadata.

    Args:
        distance_cm: Ultrasonic distance that triggered this capture.

    Returns:
        tuple: (image_path, sidecar_path, entry_id)
    """
    entry_id = uuid.uuid4().hex[:12]
    timestamp = datetime.now(timezone.utc).isoformat()

    image_path = BUFFER_DIR / f"{entry_id}.jpg"
    sidecar_path = BUFFER_DIR / f"{entry_id}.json"

    sidecar_data = {
        'entry_id': entry_id,
        'timestamp': timestamp,
        'distance_cm': round(distance_cm, 1),
        'status': 'pending',       # pending → processing → done / error
        'image_file': image_path.name,
        'products': None,
        'firebase_doc_id': None,
        'image_url': None,
    }

    with open(sidecar_path, 'w') as f:
        json.dump(sidecar_data, f, indent=2)

    logger.debug(f"Buffer entry created: {entry_id}")
    return image_path, sidecar_path, entry_id


def enqueue(image_path, sidecar_path):
    """
    Add a buffer entry to the processing queue.

    Args:
        image_path: Path to the captured image.
        sidecar_path: Path to the JSON sidecar file.
    """
    item = {
        'image_path': str(image_path),
        'sidecar_path': str(sidecar_path),
    }
    buffer_queue.put(item)
    logger.debug(f"Enqueued: {Path(image_path).stem}")


def update_sidecar(sidecar_path, **updates):
    """
    Update fields in a sidecar JSON file.

    Args:
        sidecar_path: Path to the .json sidecar.
        **updates: Key-value pairs to update.
    """
    path = Path(sidecar_path)
    try:
        with open(path, 'r') as f:
            data = json.load(f)

        data.update(updates)

        with open(path, 'w') as f:
            json.dump(data, f, indent=2)

    except Exception as e:
        logger.error(f"Failed to update sidecar {path.name}: {e}")


def mark_done(sidecar_path):
    """Mark a buffer entry as successfully processed."""
    update_sidecar(sidecar_path, status='done')


def mark_error(sidecar_path, error_msg=""):
    """Mark a buffer entry as failed."""
    update_sidecar(sidecar_path, status='error', error=str(error_msg))


def cleanup_entry(image_path, sidecar_path):
    """
    Delete processed buffer files (image + sidecar).

    Only call this after the entry has been fully uploaded to Firebase.
    """
    for p in [image_path, sidecar_path]:
        path = Path(p)
        try:
            if path.exists():
                path.unlink()
                logger.debug(f"Cleaned up: {path.name}")
        except Exception as e:
            logger.warning(f"Cleanup failed for {path.name}: {e}")


def recover():
    """
    Scan the buffer directory for unprocessed entries and re-queue them.

    Called on startup to recover from crashes. Only re-queues entries
    with status "pending" or "processing" (not "done" or "error").
    """
    recovered = 0
    done_cleaned = 0

    for sidecar_path in BUFFER_DIR.glob("*.json"):
        try:
            with open(sidecar_path, 'r') as f:
                data = json.load(f)

            status = data.get('status', 'pending')
            image_path = BUFFER_DIR / data.get('image_file', '')

            if status in ('pending', 'processing'):
                if image_path.exists():
                    enqueue(str(image_path), str(sidecar_path))
                    # Reset status to pending for reprocessing
                    update_sidecar(str(sidecar_path), status='pending')
                    recovered += 1
                else:
                    # Image missing — mark as error
                    mark_error(str(sidecar_path), "Image file missing on recovery")
                    logger.warning(f"Image missing for {sidecar_path.name}")

            elif status == 'done':
                # Clean up completed entries left from previous run
                cleanup_entry(str(image_path), str(sidecar_path))
                done_cleaned += 1

        except Exception as e:
            logger.error(f"Recovery error for {sidecar_path.name}: {e}")

    logger.info(
        f"Buffer recovery: {recovered} entries re-queued, "
        f"{done_cleaned} completed entries cleaned"
    )
    return recovered


def get_queue_size():
    """Return the current queue size."""
    return buffer_queue.qsize()
