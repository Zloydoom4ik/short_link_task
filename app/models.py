"""Pydantic models for request/response validation"""
from pydantic import BaseModel, Field
from typing import Optional


class ShortenRequest(BaseModel):
    """Request model for shortening URL"""
    url: str = Field(..., min_length=1, max_length=2048)
    custom_short_url: Optional[str] = Field(None, min_length=3, max_length=20)

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "url": "https://github.com/python/cpython",
                    "custom_short_url": "python"
                }
            ]
        }
    }


class ShortenResponse(BaseModel):
    """Response model for shortened URL"""
    short_url: str
    original_url: str
    code: str

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "short_url": "http://localhost:8000/abc123",
                    "original_url": (
                        "https://www.example.com/very/long/url"
                    ),
                    "code": "abc123"
                }
            ]
        }
    }


class ErrorResponse(BaseModel):
    """Error response model"""
    detail: str

    model_config = {
        "json_schema_extra": {
            "examples": [
                {"detail": "Invalid URL format"},
                {"detail": "Custom short URL already exists"}
            ]
        }
    }


class StatsResponse(BaseModel):
    """Response model for URL statistics"""
    short_url: str
    original_url: str
    clicks: int
    created_at: str

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "short_url": "abc123",
                    "original_url": "https://www.example.com",
                    "clicks": 42,
                    "created_at": "2025-02-14T10:30:00"
                }
            ]
        }
    }
