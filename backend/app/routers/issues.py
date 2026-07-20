"""
Issues Router - Civic issue routing endpoints.

GET /api/v1/route-issue?query=pothole
    Routes a civic issue keyword to the correct governance tier based on
    the responsibility_matrix table. Returns which tier (local/state/national)
    is constitutionally responsible and the specific legal reference.

GET /api/v1/issues
    Returns all entries from the responsibility matrix. Used by the frontend
    to render the interactive "Issue Router" tag array.

The constitutional basis for this routing:
- Local issues: 74th Amendment, Schedule 12 (18 subjects for municipalities)
- State issues: Constitution Schedule 7, State List (66 entries)
- National issues: Constitution Schedule 7, Union List (100 entries)
- Shared issues: Concurrent List (52 entries, both state & centre)
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional

from app.schemas.issues import IssueRouteResponse, IssueListResponse
from app.services.issue_service import (
    route_issue_by_query,
    route_issue_by_id,
    list_all_issues,
)

router = APIRouter()


@router.get("/route-issue", response_model=IssueRouteResponse)
async def route_issue(
    query: Optional[str] = Query(
        None, description="Issue keyword to search, e.g. 'pothole'"
    ),
    issue_id: Optional[int] = Query(
        None, description="Direct issue ID from responsibility matrix"
    ),
):
    """
    Route a civic issue to its responsible governance tier.

    Two lookup modes:
    - By keyword (query): fuzzy search against issue_keyword column
    - By ID (issue_id): direct lookup for known issues

    If both are provided, issue_id takes precedence.
    If neither is provided, returns 400.

    Example: GET /api/v1/route-issue?query=pothole
    Returns: tier_responsible="local", constitutional_reference="74th Amendment..."
    """
    if query is None and issue_id is None:
        raise HTTPException(
            status_code=400,
            detail="Either 'query' or 'issue_id' parameter is required.",
        )

    try:
        if issue_id is not None:
            result = route_issue_by_id(issue_id)
        else:
            result = route_issue_by_query(query)
        return result
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Issue routing failed: {str(e)}",
        )


@router.get("/issues", response_model=IssueListResponse)
async def get_all_issues():
    """
    List all civic issues from the responsibility matrix.

    The frontend calls this on page load to populate the interactive tag array.
    Each tag, when clicked, highlights which governance tier card is responsible.
    """
    try:
        result = list_all_issues()
        return result
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch issues: {str(e)}",
        )
