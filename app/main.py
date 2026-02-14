"""Main FastAPI application for URL shortener"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse

from app.database import (
    init_database,
    save_url,
    get_url_by_short_url,
    short_url_exists,
    get_url_stats
)
from app.models import (
    ShortenRequest,
    ShortenResponse,
    ErrorResponse,
    StatsResponse
)
from app.utils import (
    generate_short_url,
    validate_url,
    validate_custom_short_url
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    # Startup
    logger.info("Starting URL Shortener application...")
    init_database()
    yield
    # Shutdown
    logger.info("Shutting down URL Shortener application...")


app = FastAPI(
    title="URL Shortener",
    description="Simple URL shortening service with FastAPI and SQLite",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/", tags=["Health"])
async def root():
    """Health check endpoint"""
    logger.info("Health check requested")
    return {
        "status": "ok",
        "message": "URL Shortener API is running",
        "endpoints": {
            "shorten": "POST /shorten",
            "redirect": "GET /{code}",
            "stats": "GET /stats/{code}"
        }
    }


@app.post(
    "/shorten",
    response_model=ShortenResponse,
    status_code=201,
    tags=["URL Shortening"],
    responses={
        201: {"description": "URL shortened successfully"},
        400: {
            "model": ErrorResponse,
            "description": "Invalid request"
        },
        409: {
            "model": ErrorResponse,
            "description": "Custom short URL already exists"
        }
    }
)
async def shorten_url(request: ShortenRequest, http_request: Request):
    """Shorten a URL"""
    logger.info(f"Shortening URL: {request.url}")

    if not validate_url(request.url):
        logger.warning(f"Invalid URL format: {request.url}")
        raise HTTPException(
            status_code=400,
            detail=(
                "Invalid URL format. "
                "Must start with http:// or https://"
            )
        )

    if request.custom_short_url:
        short_url = request.custom_short_url

        if not validate_custom_short_url(short_url):
            logger.warning(f"Invalid custom short URL: {short_url}")
            raise HTTPException(
                status_code=400,
                detail=(
                    "Invalid custom short URL. "
                    "Must be 3-20 alphanumeric characters"
                )
            )

        if short_url_exists(short_url):
            logger.warning(
                f"Custom short URL already exists: {short_url}"
            )
            raise HTTPException(
                status_code=409,
                detail=f"Custom short URL '{short_url}' already exists"
            )
    else:
        max_attempts = 10
        for attempt in range(max_attempts):
            short_url = generate_short_url()
            if not short_url_exists(short_url):
                break
        else:
            logger.error(
                "Failed to generate unique short URL after max attempts"
            )
            raise HTTPException(
                status_code=500,
                detail=(
                    "Failed to generate unique short URL. "
                    "Please try again"
                )
            )

    # Save to database
    if not save_url(short_url, request.url):
        logger.error(f"Failed to save URL with short_url: {short_url}")
        raise HTTPException(
            status_code=500,
            detail="Failed to save URL"
        )

    base_url = str(http_request.base_url).rstrip('/')
    full_short_url = f"{base_url}/{short_url}"

    logger.info(f"Successfully created short URL: {full_short_url}")

    return ShortenResponse(
        short_url=full_short_url,
        original_url=request.url,
        code=short_url
    )


@app.get(
    "/{code}",
    tags=["URL Redirect"],
    responses={
        307: {"description": "Redirect to original URL"},
        404: {
            "model": ErrorResponse,
            "description": "Code not found"
        }
    }
)
async def redirect_to_url(code: str):
    """Redirect to original URL by code"""
    logger.info(f"Redirect requested for code: {code}")

    original_url = get_url_by_short_url(code)

    if not original_url:
        logger.warning(f"Code not found: {code}")
        raise HTTPException(
            status_code=404,
            detail=f"Code '{code}' not found"
        )

    logger.info(f"Redirecting {code} -> {original_url}")
    return RedirectResponse(url=original_url, status_code=307)


@app.get(
    "/stats/{code}",
    response_model=StatsResponse,
    tags=["Statistics"],
    responses={
        200: {"description": "URL statistics"},
        404: {
            "model": ErrorResponse,
            "description": "Code not found"
        }
    }
)
async def get_stats(code: str):
    """Get statistics for a shortened URL (bonus feature)"""
    logger.info(f"Stats requested for code: {code}")

    stats = get_url_stats(code)

    if not stats:
        logger.warning(f"Code not found for stats: {code}")
        raise HTTPException(
            status_code=404,
            detail=f"Code '{code}' not found"
        )

    original_url, clicks, created_at = stats

    return StatsResponse(
        code=code,
        original_url=original_url,
        clicks=clicks,
        created_at=created_at
    )
