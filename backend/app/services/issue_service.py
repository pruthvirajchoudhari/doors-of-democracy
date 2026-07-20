"""
Issue Service - Civic issue routing logic.

Maps citizen-reported problems to the correct governance tier using the
responsibility_matrix table. This is a lookup + fuzzy search system, not AI.

The constitutional basis:
- India's Constitution (Schedule 7) divides powers into three lists:
  - Union List (97 subjects) -> Parliament (MP handles)
  - State List (66 subjects) -> State Legislature (MLA handles)
  - Concurrent List (47 subjects) -> Both, but Centre prevails on conflict
- The 74th Amendment (1992) devolved 18 subjects to urban local bodies (municipalities)
  via Schedule 12, making Ward Corporators responsible for roads, water, sanitation, etc.

Search strategy:
1. Try exact substring match on the full query
2. Fallback: try each word individually (handles multi-word queries like "road repair")
3. If nothing matches: return "unknown" with guidance to contact local ward office
"""

from app.database import get_connection
from app.schemas.issues import IssueRouteResponse, IssueListResponse


# Human-readable descriptions for each tier, shown in the API response
# and displayed on the frontend when an issue tag is clicked.
TIER_DESCRIPTIONS = {
    "local": (
        "This issue falls under the jurisdiction of your local Municipal Corporation "
        "(Ward Corporator) as per the 74th Constitutional Amendment."
    ),
    "state": (
        "This issue is under the purview of your State Assembly representative "
        "(MLA) as per the State List of the Constitution."
    ),
    "national": (
        "This issue comes under the Central Government's jurisdiction, "
        "represented by your Member of Parliament (MP) as per the Union List."
    ),
}


def route_issue_by_query(query: str) -> IssueRouteResponse:
    """
    Resolve which governance tier handles a civic issue by keyword search.

    Uses case-insensitive LIKE matching against the responsibility_matrix table.
    If the full query doesn't match, tries individual words as a fallback.

    Args:
        query: User's issue description, e.g. "pothole", "stray dog", "broken streetlight"

    Returns:
        IssueRouteResponse with the responsible tier and constitutional reference.
        If no match found, tier_responsible will be "unknown".
    """
    conn = get_connection()
    search_term = f"%{query.lower().strip()}%"

    # First attempt: match the full query string
    row = conn.execute(
        "SELECT * FROM responsibility_matrix WHERE LOWER(issue_keyword) LIKE ? LIMIT 1",
        (search_term,),
    ).fetchone()

    if row is None:
        # Fallback: try matching individual words from the query
        # This handles cases like "fix the pothole" -> matches "pothole"
        words = query.lower().strip().split()
        for word in words:
            if len(word) < 3:
                continue  # Skip short words (the, is, a, etc.)
            row = conn.execute(
                "SELECT * FROM responsibility_matrix WHERE LOWER(issue_keyword) LIKE ? LIMIT 1",
                (f"%{word}%",),
            ).fetchone()
            if row:
                break

    conn.close()

    # No match found - graceful fallback with guidance
    if row is None:
        return IssueRouteResponse(
            issue_keyword=query,
            tier_responsible="unknown",
            constitutional_reference=(
                "Not found in responsibility matrix. "
                "Please contact your local ward office for guidance."
            ),
            description=(
                "This issue could not be automatically routed. "
                "We recommend starting with your local ward corporator."
            ),
        )

    return IssueRouteResponse(
        issue_keyword=row["issue_keyword"],
        tier_responsible=row["tier_responsible"],
        constitutional_reference=row["constitutional_reference"],
        description=TIER_DESCRIPTIONS.get(row["tier_responsible"], ""),
    )


def route_issue_by_id(issue_id: int) -> IssueRouteResponse:
    """
    Resolve issue routing by direct database ID.

    Used when the frontend already knows the issue ID (e.g., from a previous
    /issues call) and wants to fetch routing details without a keyword search.

    Args:
        issue_id: Primary key from the responsibility_matrix table

    Returns:
        IssueRouteResponse, or "unknown" tier if ID doesn't exist.
    """
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM responsibility_matrix WHERE id = ?", (issue_id,)
    ).fetchone()
    conn.close()

    if row is None:
        return IssueRouteResponse(
            issue_keyword="unknown",
            tier_responsible="unknown",
            constitutional_reference="Issue ID not found in database.",
            description="No matching issue found for the provided ID.",
        )

    return IssueRouteResponse(
        issue_keyword=row["issue_keyword"],
        tier_responsible=row["tier_responsible"],
        constitutional_reference=row["constitutional_reference"],
        description=TIER_DESCRIPTIONS.get(row["tier_responsible"], ""),
    )


def list_all_issues() -> IssueListResponse:
    """
    Fetch all issues from the responsibility matrix.

    Called by the frontend on page load to populate the interactive issue tag
    array. Each tag represents a civic problem that can be clicked to highlight
    which governance tier card is responsible.

    Returns:
        IssueListResponse with all issues and total count.
    """
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM responsibility_matrix ORDER BY id"
    ).fetchall()
    conn.close()

    issues = [
        IssueRouteResponse(
            issue_keyword=row["issue_keyword"],
            tier_responsible=row["tier_responsible"],
            constitutional_reference=row["constitutional_reference"],
            description=TIER_DESCRIPTIONS.get(row["tier_responsible"], ""),
        )
        for row in rows
    ]

    return IssueListResponse(issues=issues, total=len(issues))
