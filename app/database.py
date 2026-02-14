"""Database module for URL shortener using SQLite3"""
import sqlite3
import logging
from contextlib import contextmanager
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

DATABASE_PATH = "urls.db"


def init_database() -> None:
    """Initialize database and create tables if they don't exist"""
    logger.info("Initializing database...")
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS urls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                short_url TEXT UNIQUE NOT NULL,
                original_url TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                clicks INTEGER DEFAULT 0
            )
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_short_url
            ON urls(short_url)
        """)
        conn.commit()
        logger.info("Database initialized successfully")


@contextmanager
def get_db_connection():
    """Context manager for database connections"""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def save_url(short_url: str, original_url: str) -> bool:
    """Save shortened URL to database"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO urls (short_url, original_url) VALUES (?, ?)",
                (short_url, original_url)
            )
            conn.commit()
            logger.info(f"Saved URL with short_url: {short_url}")
            return True
    except sqlite3.IntegrityError:
        logger.warning(f"Short URL {short_url} already exists")
        return False


def get_url_by_short_url(short_url: str) -> Optional[str]:
    """Get original URL by short code and increment click counter"""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        # Get URL
        cursor.execute(
            "SELECT original_url FROM urls WHERE short_url = ?",
            (short_url,)
        )
        row = cursor.fetchone()

        if row:
            # Increment click counter
            cursor.execute(
                "UPDATE urls SET clicks = clicks + 1 "
                "WHERE short_url = ?",
                (short_url,)
            )
            conn.commit()
            logger.info(f"Retrieved URL for short_url: {short_url}")
            return row["original_url"]

        logger.warning(f"Short URL not found: {short_url}")
        return None


def short_url_exists(short_url: str) -> bool:
    """Check if short_url already exists in database"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT 1 FROM urls WHERE short_url = ?",
            (short_url,)
        )
        return cursor.fetchone() is not None


def get_url_stats(short_url: str) -> Optional[Tuple[str, int, str]]:
    """Get URL statistics"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT original_url, clicks, created_at "
            "FROM urls WHERE short_url = ?",
            (short_url,)
        )
        row = cursor.fetchone()

        if row:
            return (
                row["original_url"],
                row["clicks"],
                row["created_at"]
            )
        return None
