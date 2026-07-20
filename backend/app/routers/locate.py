"""
Locate Router - Core geospatial endpoint.

POST /api/v1/locate
Accepts a lat/lng point and returns the political representatives for that
exact location across all 3 tiers of Indian governance.

This is the primary user-facing API: the frontend sends the user's GPS coordinates
(or manually entered lat/lng), and this endpoint resolves:
- Which municipal ward polygon contains the point -> Ward Corporator
- Which assembly constituency polygon contains the point -> MLA
- Which parliamentary constituency polygon contains the point -> MP

The actual spatial logic lives in services/locate_service.py.
"""

from fastapi import APIRouter, HTTPException

from app.schemas.locate import LocateRequest, LocateResponse
from app.services.locate_service import find_representatives

router = APIRouter()


@router.post("/locate", response_model=LocateResponse)
async def locate_representatives(request: LocateRequest):
    """
    Resolve a geographic point to its political representatives.

    Performs point-in-polygon checks against all three boundary tables:
    1. ward_boundaries (Local tier - 74th Amendment)
    2. assembly_constituencies (State tier - State List)
    3. parliamentary_constituencies (National tier - Union List)

    Also logs the search to users_searches for analytics.

    Args:
        request: LocateRequest with lat (-90 to 90) and lng (-180 to 180)

    Returns:
        LocateResponse with ward, assembly, and parliamentary info (any can be null
        if the point doesn't fall within a seeded boundary)
    """
    try:
        result = find_representatives(request.lat, request.lng)
        return result
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Geospatial query failed: {str(e)}",
        )
