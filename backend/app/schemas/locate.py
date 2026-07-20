"""
Pydantic schemas for the /locate endpoint.

These models define the request/response contract for the geospatial lookup API.
The response includes representative metadata AND their constitutional mandates -
the specific legal subjects each tier is responsible for.

Mandate data is hardcoded as defaults because it's tier-level legal fact, not
per-representative data. Every Ward Corporator in India has the same 18 Schedule 12
subjects; every MLA handles the same State List subjects. The mandates come from:
- Local: 74th Amendment, Schedule 12 (18 subjects for municipalities)
- State: Constitution Schedule 7, State List
- National: Constitution Schedule 7, Union List
"""

from pydantic import BaseModel, Field
from typing import Optional


class LocateRequest(BaseModel):
    """
    Input for the locate endpoint.
    Coordinates must be in WGS84 decimal degrees (standard GPS format).
    """

    lat: float = Field(
        ..., ge=-90, le=90, description="Latitude in decimal degrees"
    )
    lng: float = Field(
        ..., ge=-180, le=180, description="Longitude in decimal degrees"
    )


class WardInfo(BaseModel):
    """
    Local tier representative data - Ward Corporator.

    The Ward Corporator is the most granular elected representative, responsible
    for a geographic ward within a Municipal Corporation. Their jurisdiction
    is defined by the 74th Amendment (1992) which devolved 18 subjects to
    urban local bodies via Schedule 12 of the Constitution.
    """

    id: int
    ward_number: int
    ward_name: str
    corporator_name: str
    corporation_name: str  # e.g., "Pune Municipal Corporation (PMC)"
    fund_allocated: float  # Total ward fund allocation in INR
    fund_utilized: float  # Amount spent so far in INR
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None

    # Constitutional mandates - subjects the Corporator is legally responsible for
    # Source: 74th Amendment, Schedule 12
    mandates: list[str] = [
        "Roads, bridges, and footpaths (74th Amendment, Schedule 12, Entry 3)",
        "Water supply and sanitation (74th Amendment, Schedule 12, Entry 5)",
        "Public health and solid waste management (74th Amendment, Schedule 12, Entry 6)",
        "Street lighting (74th Amendment, Schedule 12, Entry 10)",
        "Urban planning and town planning (74th Amendment, Schedule 12, Entry 1)",
    ]


class AssemblyInfo(BaseModel):
    """
    State tier representative data - MLA (Member of Legislative Assembly).

    The MLA represents an Assembly Constituency in the state legislature.
    Their jurisdiction covers subjects from the State List (Schedule 7)
    including police, public health, agriculture, and local governance oversight.
    """

    id: int
    ac_number: int  # Official Election Commission AC number
    ac_name: str
    mla_name: str
    party: str
    fund_allocated: float  # MLA LAD fund allocation in INR
    fund_utilized: float
    contact_details: Optional[str] = None

    # Constitutional mandates - subjects the MLA handles at state level
    # Source: Constitution Schedule 7, State List
    mandates: list[str] = [
        "Law and order, policing (State List, Entry 1-2)",
        "Public health and hospitals (State List, Entry 6)",
        "Education policy implementation (Concurrent List, Entry 25)",
        "Agriculture and land reforms (State List, Entry 14-18)",
        "Local government supervision (State List, Entry 5)",
    ]


class ParliamentaryInfo(BaseModel):
    """
    National tier representative data - MP (Member of Parliament).

    The MP represents a Parliamentary Constituency in the Lok Sabha.
    Their jurisdiction covers subjects from the Union List (Schedule 7)
    including defence, railways, telecom, and banking. MPs also get MPLADS
    (Members of Parliament Local Area Development Scheme) funds for local projects.
    """

    id: int
    pc_number: int  # Official Election Commission PC number
    pc_name: str
    mp_name: str
    party: str
    fund_allocated: float  # MPLADS fund allocation in INR
    fund_utilized: float
    contact_details: Optional[str] = None

    # Constitutional mandates - subjects the MP handles at national level
    # Source: Constitution Schedule 7, Union List
    mandates: list[str] = [
        "Defence and national security (Union List, Entry 1-3)",
        "Railways, highways, telecom (Union List, Entry 22-31)",
        "Banking, currency, foreign exchange (Union List, Entry 36-46)",
        "MPLADS fund utilization for local development",
        "Legislative oversight of central government schemes",
    ]


class LocateResponse(BaseModel):
    """
    Complete response from the /locate endpoint.

    Contains representative data for all three tiers. Any tier can be null
    if the user's coordinates don't fall within a seeded boundary polygon.
    The 'found' flag is True if at least one tier was resolved.
    """

    ward: Optional[WardInfo] = None
    assembly: Optional[AssemblyInfo] = None
    parliamentary: Optional[ParliamentaryInfo] = None
    coordinates: dict = {"lat": 0.0, "lng": 0.0}  # Echo back the queried point
    found: bool = False  # True if any tier resolved
