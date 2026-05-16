"""
processor.py — Async consumer thread for the detection pipeline.

Pulls items from buffer_queue (Correction #4: queue.Queue),
processes them through:
  1. Gemini Vision API → product detection
  2. Firebase Storage → image upload
  3. Firestore → save detection document
  4. RTDB → update latest detection
  5. CSV → debug log entry
  6. Cleanup → remove buffer files
"""

import logging
import threading

from pipeline.buffer_manager import buffer_queue, update_sidecar, mark_done, mark_error, cleanup_entry
from pipeline.csv_logger import log_detection
from core.detector import ProductDetector
from services import firebase_service

logger = logging.getLogger(__name__)

# Module-level state
_thread = None
_running = False
_detector = None


def start():
    """Start the processor consumer thread."""
    global _thread, _running, _detector
    _running = True
    _detector = ProductDetector()

    _thread = threading.Thread(target=_process_loop, daemon=True, name="Processor")
    _thread.start()
    logger.info("Processor thread started")


def stop():
    """Signal the processor to stop."""
    global _running
    _running = False
    logger.info("Processor thread stopping")


def _process_loop():
    """
    Main consumer loop — blocks on queue.get(), processes each item.
    """
    while _running:
        try:
            # Block with timeout so we can check _running periodically
            try:
                item = buffer_queue.get(timeout=2.0)
            except Exception:
                continue  # timeout — loop back and check _running

            image_path = item['image_path']
            sidecar_path = item['sidecar_path']

            logger.info(f"Processing: {image_path}")
            update_sidecar(sidecar_path, status='processing')

            try:
                # Step 1: Gemini detection
                products = _detector.detect(image_path)
                update_sidecar(sidecar_path, products=products)

                # Step 2: Removed Firebase Storage upload per user request
                image_url = ""
                update_sidecar(sidecar_path, image_url=image_url)

                # Step 3: Read sidecar for full metadata
                import json
                with open(sidecar_path, 'r') as f:
                    sidecar_data = json.load(f)

                detection_data = {
                    'timestamp': sidecar_data.get('timestamp', ''),
                    'distance_cm': sidecar_data.get('distance_cm', 0),
                    'image_url': image_url or '',
                    'products': products,
                    'product_count': len(products),
                    'device_id': sidecar_data.get('entry_id', ''),
                }

                # Step 4: Save to Firestore
                doc_id = firebase_service.save_detection(detection_data)
                update_sidecar(sidecar_path, firebase_doc_id=doc_id)

                # Step 5: Update RTDB latest detection
                firebase_service.update_latest_detection(detection_data)

                # Step 6: Log to CSV
                product_names = [p.get('name', '') for p in products]
                log_detection(
                    timestamp=sidecar_data.get('timestamp', ''),
                    image_file=sidecar_data.get('image_file', ''),
                    distance_cm=sidecar_data.get('distance_cm', 0),
                    products_detected=len(products),
                    product_names=product_names,
                    firebase_doc_id=doc_id or '',
                    status='success',
                )

                # Step 7: Mark done and clean up buffer
                mark_done(sidecar_path)
                # cleanup_entry(image_path, sidecar_path)
                logger.info(f"Cleanup disabled: Kept {image_path} and {sidecar_path} for inspection")

                logger.info(
                    f"Detection complete: {len(products)} product(s), "
                    f"doc_id={doc_id}"
                )

            except Exception as e:
                logger.error(f"Processing failed for {image_path}: {e}")
                mark_error(sidecar_path, str(e))

                # Log failure to CSV
                log_detection(
                    timestamp='',
                    image_file=image_path,
                    distance_cm=0,
                    products_detected=0,
                    product_names=[],
                    firebase_doc_id='',
                    status=f'error: {e}',
                )

            finally:
                buffer_queue.task_done()

        except Exception as e:
            logger.error(f"Processor loop error: {e}")
