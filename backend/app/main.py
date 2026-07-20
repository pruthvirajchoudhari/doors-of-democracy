"""
Doors of Democracy - FastAPI Application Entry Point.

This is the main module that creates the FastAPI app instance, configures
middleware, and registers all API routers.

Run with: uvicorn app.main:app --reload --port 8000
Docs at:  http://localhost:8000/docs
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_database
from app.routers import locate, issues

# Create the FastAPI application
app = FastAPI(
    title="Doors of Democracy API",
    description=(
        "Hyper-local civic representative lookup. "
        "Given a lat/lng coordinate, resolves the exact Ward Corporator, MLA, and MP "
        "using spatial point-in-polygon queries against boundary data."
    ),
    version="1.0.0",
)

# CORS middleware: allows the Next.js frontend (port 3000) to call this API (port 8000)
# Without this, browsers block cross-origin requests.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup():
    """
    On server start, ensure the database schema exists.
    This is idempotent - safe to run every time the server restarts.
    """
    init_database()


@app.get("/health")
async def health_check():
    """Simple health check endpoint for monitoring/load balancers."""
    return {"status": "healthy", "service": "doors-of-democracy-api"}


# Register API routers under /api/v1 prefix
# - /api/v1/locate   -> resolve coordinates to representatives
# - /api/v1/issues   -> list all civic issues
# - /api/v1/route-issue -> route a specific issue to the correct tier
app.include_router(locate.router, prefix="/api/v1", tags=["locate"])
app.include_router(issues.router, prefix="/api/v1", tags=["issues"])
