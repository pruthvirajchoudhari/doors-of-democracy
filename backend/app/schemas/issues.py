"""
Pydantic schemas for the issue routing endpoints.

These models define the response structure for /route-issue and /issues.
The issue router maps civic problems to the governance tier that is
constitutionally responsible for handling them.
"""

from pydantic import BaseModel


class IssueRouteResponse(BaseModel):
    """
    Response for a single issue routing query.

    Fields:
    - issue_keyword: The canonical issue name from our database (e.g., "pothole")
    - tier_responsible: "local", "state", "national", or "unknown"
    - constitutional_reference: The specific legal provision (e.g., "74th Amendment, Schedule 12, Entry 3")
    - description: Human-readable explanation of why this tier handles it
    """

    issue_keyword: str
    tier_responsible: str  # "local" | "state" | "national" | "unknown"
    constitutional_reference: str
    description: str


class IssueListResponse(BaseModel):
    """
    Response for the /issues endpoint - returns all issues for the frontend tag array.

    The frontend renders each issue as a clickable tag. When clicked, the
    corresponding governance tier card gets highlighted and non-responsible
    tiers get dimmed.
    """

    issues: list[IssueRouteResponse]
    total: int
