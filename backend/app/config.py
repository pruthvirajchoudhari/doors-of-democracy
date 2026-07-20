"""
Application configuration.

Centralized settings for the Doors of Democracy backend.
Uses plain class (no .env file dependency) to keep things simple for a pilot project.
In production, swap this for pydantic-settings with environment variable support.
"""

from typing import List


class Settings:
    # Origins allowed to make cross-origin requests to this API.
    # The Next.js frontend runs on port 3000 during local development.
    cors_origins: List[str] = ["http://localhost:3000"]

    # Uvicorn server binding - 0.0.0.0 allows access from other devices on the network.
    host: str = "0.0.0.0"
    port: int = 8000


# Singleton instance used throughout the app via `from app.config import settings`
settings = Settings()
