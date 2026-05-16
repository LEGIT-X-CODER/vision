"""
network.py — Internet connectivity check.

Correction #10: Uses requests.get() with HTTPS instead of ping-only.
Performs a full DNS resolve + HTTPS handshake to verify real connectivity.
"""

import time
import logging
import requests

from config.settings import (
    NETWORK_CHECK_URL, NETWORK_CHECK_TIMEOUT, NETWORK_RETRY_INTERVAL,
)

logger = logging.getLogger(__name__)


def check_internet():
    """
    Check if internet is available.

    Returns:
        bool: True if connected, False otherwise.
    """
    try:
        requests.get(NETWORK_CHECK_URL, timeout=NETWORK_CHECK_TIMEOUT)
        return True
    except (requests.ConnectionError, requests.Timeout, requests.RequestException):
        return False


def wait_for_internet():
    """
    Block until internet connectivity is available.
    Retries every NETWORK_RETRY_INTERVAL seconds.
    """
    if check_internet():
        logger.info("Internet connectivity confirmed")
        return True

    logger.warning("No internet — waiting for connectivity...")

    while True:
        time.sleep(NETWORK_RETRY_INTERVAL)
        if check_internet():
            logger.info("Internet connectivity restored")
            return True
        logger.debug(f"Still no internet, retrying in {NETWORK_RETRY_INTERVAL}s...")
