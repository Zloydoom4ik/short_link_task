"""Utility functions for URL shortener"""
import random
import string
import logging

logger = logging.getLogger(__name__)

# Characters for short URL generation (alphanumeric, case-sensitive)
ALPHABET = string.ascii_letters + string.digits  # a-z, A-Z, 0-9
SHORT_URL_LENGTH = 6  # 62^6 = ~56 billion combinations


def generate_short_url(length: int = SHORT_URL_LENGTH) -> str:
    """Generate random short URL code"""
    short_url = ''.join(random.choices(ALPHABET, k=length))
    logger.debug(f"Generated short_url: {short_url}")
    return short_url


def validate_url(url: str) -> bool:
    """Validate original URL"""
    if not url:
        return False

    # Must start with http:// or https://
    if not (url.startswith('http://') or url.startswith('https://')):
        return False

    # Must have at least domain name
    if len(url) < 12:  # http://a.co is minimum
        return False

    return True


def validate_custom_short_url(short_url: str) -> bool:
    """Validate custom short URL"""
    if not short_url:
        return False

    # 3-20 characters
    if not (3 <= len(short_url) <= 20):
        return False

    # Only alphanumeric characters
    if not all(c in ALPHABET for c in short_url):
        return False

    return True
