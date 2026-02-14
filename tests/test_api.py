"""Tests for URL shortener API"""
import pytest
from fastapi.testclient import TestClient
import os

from app.main import app


@pytest.fixture(scope="function")
def client():
    """Create a test client with clean database for each test """
    # Use test database
    test_db = "test_urls.db"

    # Remove old test database if exists
    if os.path.exists(test_db):
        os.remove(test_db)

    # Temporarily change database path
    import app.database as db
    original_db = db.DATABASE_PATH
    db.DATABASE_PATH = test_db

    # Initialize test database
    db.init_database()

    # Create test client
    with TestClient(app) as test_client:
        yield test_client

    # Cleanup
    db.DATABASE_PATH = original_db
    if os.path.exists(test_db):
        os.remove(test_db)


class TestHealthCheck:
    """Tests for health check endpoint"""

    def test_root_endpoint(self, client):
        """Test root endpoint returns OK"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "endpoints" in data


class TestShortenURL:
    """Tests for URL shortening endpoint"""

    def test_shorten_url_success(self, client):
        """Test successful URL shortening"""
        response = client.post(
            "/shorten",
            json={"url": "https://www.example.com/very/long/url"}
        )

        assert response.status_code == 201
        data = response.json()
        assert "short_url" in data
        assert "code" in data
        assert data["original_url"] == (
            "https://www.example.com/very/long/url"
        )
        assert len(data["code"]) == 6

    def test_shorten_url_with_custom_code(self, client):
        """Test URL shortening with custom code"""
        response = client.post(
            "/shorten",
            json={
                "url": "https://github.com/python/cpython",
                "custom_short_url": "python"
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert data["code"] == "python"
        assert "python" in data["short_url"]

    def test_shorten_url_invalid_format(self, client):
        """Test URL shortening with invalid URL format"""
        response = client.post(
            "/shorten",
            json={"url": "not-a-valid-url"}
        )

        assert response.status_code == 400
        assert "Invalid URL format" in response.json()["detail"]

    def test_shorten_url_duplicate_custom_code(self, client):
        """Test URL shortening with duplicate custom code"""
        # First request
        client.post(
            "/shorten",
            json={
                "url": "https://example.com",
                "custom_short_url": "test123"
            }
        )

        # Second request with same code
        response = client.post(
            "/shorten",
            json={
                "url": "https://another-example.com",
                "custom_short_url": "test123"
            }
        )

        assert response.status_code == 409
        assert "already exists" in response.json()["detail"]

    def test_shorten_url_invalid_custom_code_too_short(self, client):
        """Test URL shortening with too short custom code"""
        response = client.post(
            "/shorten",
            json={
                "url": "https://example.com",
                "custom_short_url": "ab"
            }
        )
        assert response.status_code == 422

    def test_shorten_url_invalid_custom_code_special_chars(self, client):
        """Test URL shortening with special characters in code"""
        response = client.post(
            "/shorten",
            json={
                "url": "https://example.com",
                "custom_short_url": "test-123"
            }
        )
        assert response.status_code == 400


class TestRedirect:
    """Tests for redirect endpoint"""

    def test_redirect_success(self, client):
        """Test successful redirect"""
        # Create shortened URL
        shorten_response = client.post(
            "/shorten",
            json={"url": "https://www.python.org"}
        )
        code = shorten_response.json()["code"]

        # Test redirect
        response = client.get(f"/{code}", follow_redirects=False)

        assert response.status_code == 307
        assert response.headers["location"] == "https://www.python.org"

    def test_redirect_not_found(self, client):
        """Test redirect with non-existent code"""
        response = client.get("/nonexistent", follow_redirects=False)

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_redirect_increments_clicks(self, client):
        """Test that redirect increments click counter"""
        # Create shortened URL
        shorten_response = client.post(
            "/shorten",
            json={"url": "https://www.example.com"}
        )
        code = shorten_response.json()["code"]

        # First redirect
        client.get(f"/{code}", follow_redirects=False)

        # Check stats
        stats_response = client.get(f"/stats/{code}")
        assert stats_response.json()["clicks"] == 1

        # Second redirect
        client.get(f"/{code}", follow_redirects=False)

        # Check stats again
        stats_response = client.get(f"/stats/{code}")
        assert stats_response.json()["clicks"] == 2


class TestStats:
    """Tests for statistics endpoint"""

    def test_get_stats_success(self, client):
        """Test getting stats for existing URL"""
        # Create shortened URL
        shorten_response = client.post(
            "/shorten",
            json={"url": "https://fastapi.tiangolo.com"}
        )
        code = shorten_response.json()["code"]

        # Get stats
        response = client.get(f"/stats/{code}")

        assert response.status_code == 200
        data = response.json()
        assert data["code"] == code
        assert data["original_url"] == "https://fastapi.tiangolo.com"
        assert data["clicks"] == 0
        assert "created_at" in data

    def test_get_stats_not_found(self, client):
        """Test getting stats for non-existent code"""
        response = client.get("/stats/nonexistent")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_get_stats_after_clicks(self, client):
        """Test stats update after redirects"""
        # Create URL
        client.post(
            "/shorten",
            json={"url": "https://example.com", "custom_short_url": "test"}
        )

        # Make some redirects
        client.get("/test", follow_redirects=False)
        client.get("/test", follow_redirects=False)
        client.get("/test", follow_redirects=False)

        # Check stats
        stats = client.get("/stats/test").json()
        assert stats["clicks"] == 3
