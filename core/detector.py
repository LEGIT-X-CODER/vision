"""
detector.py — Google Gemini Vision API client for product detection.

Correction #1: Uses the NEW `google-genai` SDK (not deprecated google-generativeai).
Correction #5: Forces structured JSON output via response_mime_type AND strict
               prompt constraint. Double-safety: also strips markdown fences.

Usage:
    detector = ProductDetector()
    products = detector.detect("path/to/image.jpg")
    # Returns: [{"name": "...", "brand": "...", ...}, ...]
"""

import json
import time
import logging
import re

from google import genai
from google.genai import types

from config.settings import (
    GEMINI_API_KEY, GEMINI_MODEL,
    GEMINI_MAX_RETRIES, GEMINI_RETRY_BASE_DELAY,
)

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────
# Product detection prompt (Correction #5)
# ─────────────────────────────────────────────
PRODUCT_DETECTION_PROMPT = """Analyze this image and detect all products visible.

For each product detected, provide:
- name: The full product name (e.g., "Sunfeast Glucose Biscuits", "Parle-G Biscuits")
- brand: The brand name (e.g., "Sunfeast", "Parle", "Britannia")
- product_type: The type/category (e.g., "Biscuit", "Chips", "Chocolate", "Beverage")
- estimated_quantity: Number of items visible (count accurately)
- confidence: Your confidence level — "low", "medium", or "high"

Return STRICT valid JSON.
Do not include markdown, explanations, code fences, or any text outside JSON.

Return a JSON array of objects. If no products are detected, return an empty array: []"""


class ProductDetector:
    """Gemini Vision API client with retry and structured JSON output."""

    def __init__(self):
        self._client = genai.Client(api_key=GEMINI_API_KEY)
        logger.info(f"Gemini client initialized (model={GEMINI_MODEL})")

    def detect(self, image_path):
        """
        Send an image to Gemini for product detection.

        Args:
            image_path: Path to the JPEG image file.

        Returns:
            list[dict]: List of detected products, or empty list on failure.
        """
        # Read image bytes
        with open(image_path, 'rb') as f:
            image_bytes = f.read()

        image_size_kb = len(image_bytes) / 1024
        logger.info(f"Sending image to Gemini ({image_size_kb:.0f} KB)")

        # Retry with exponential backoff
        for attempt in range(1, GEMINI_MAX_RETRIES + 1):
            try:
                response = self._client.models.generate_content(
                    model=GEMINI_MODEL,
                    contents=[
                        PRODUCT_DETECTION_PROMPT,
                        types.Part.from_bytes(
                            data=image_bytes,
                            mime_type="image/jpeg"
                        ),
                    ],
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",  # Force JSON output
                    ),
                )

                # Parse the response
                raw_text = response.text
                logger.info(f"Gemini Raw Response: {raw_text}")
                products = self._parse_response(raw_text)
                logger.info(f"Gemini detected {len(products)} product(s)")
                return products

            except Exception as e:
                delay = GEMINI_RETRY_BASE_DELAY ** attempt
                logger.warning(
                    f"Gemini attempt {attempt}/{GEMINI_MAX_RETRIES} failed: {e}"
                )
                if attempt < GEMINI_MAX_RETRIES:
                    logger.info(f"Retrying in {delay}s...")
                    time.sleep(delay)

        logger.error("Gemini detection failed after all retries")
        return []

    def _parse_response(self, raw_text):
        """
        Parse Gemini response into a list of product dicts.

        Even with response_mime_type="application/json", we still
        strip markdown fences as a safety fallback (Correction #5).
        """
        text = raw_text.strip()

        # Strip markdown code fences if present
        text = re.sub(r'^```(?:json)?\s*', '', text)
        text = re.sub(r'\s*```$', '', text)
        text = text.strip()

        try:
            parsed = json.loads(text)
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {e}")
            logger.debug(f"Raw response: {raw_text[:500]}")
            return []

        # Ensure it's a list
        if isinstance(parsed, dict):
            parsed = [parsed]
        elif not isinstance(parsed, list):
            logger.error(f"Unexpected response type: {type(parsed)}")
            return []

        # Validate each product has required fields
        validated = []
        required = {"name", "brand", "product_type", "estimated_quantity"}
        for item in parsed:
            if isinstance(item, dict) and required.issubset(item.keys()):
                validated.append(item)
            else:
                logger.warning(f"Skipping malformed product entry: {item}")

        return validated
