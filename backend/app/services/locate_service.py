"""
Locate Service - Spatial point-in-polygon resolution.

This is the core geospatial engine of the application. Given a user's lat/lng,
it determines which political boundaries contain that point.

How it works:
1. Create a Shapely Point from the user's coordinates
2. Load all polygons from each boundary table
3. Check each polygon with polygon.contains(point)
4. Return the first match (boundaries should not overlap at the same tier)

Coordinate system: WGS84 (EPSG:4326) - the standard GPS coordinate system.
GeoJSON convention: coordinates are stored as [longitude, latitude] (x, y).
Shapely Point constructor: Point(x, y) = Point(lng, lat).

Performance note:
For the pilot dataset (4 wards, 1 AC, 1 PC), iterating all rows is instant.
For production (6000+ wards in India), you'd want a spatial index (R-tree)
or move to PostGIS with ST_Contains queries.
"""

import json
from shapely.geometry import shape, Point

from app.database import get_connection
from app.schemas.locate import (
    LocateResponse,
    WardInfo,
    AssemblyInfo,
    ParliamentaryInfo,
)


def find_representatives(lat: float, lng: float) -> LocateResponse:
    """
    Perform point-in-polygon spatial queries against all three boundary tables.

    Args:
        lat: Latitude in decimal degrees (-90 to 90)
        lng: Longitude in decimal degrees (-180 to 180)

    Returns:
        LocateResponse with ward, assembly, and parliamentary representatives.
        Any field can be None if the point isn't within a seeded boundary.

    Side effect:
        Logs the search coordinates and resolved names to users_searches table.
    """
    # GeoJSON and Shapely use (x, y) = (lng, lat) order
    point = Point(lng, lat)
    conn = get_connection()

    # --- Tier 1: Local Ward (74th Amendment jurisdiction) ---
    # Iterate ward polygons and find which one contains the user's point
    ward_info = None
    cursor = conn.execute("SELECT * FROM ward_boundaries")
    for row in cursor.fetchall():
        # Parse the GeoJSON text into a Shapely polygon object
        polygon = shape(json.loads(row["geom_json"]))
        if polygon.contains(point):
            ward_info = WardInfo(
                id=row["id"],
                ward_number=row["ward_number"],
                ward_name=row["ward_name"],
                corporator_name=row["corporator_name"],
                corporation_name=row["corporation_name"],
                fund_allocated=row["fund_allocated"],
                fund_utilized=row["fund_utilized"],
                contact_email=row["contact_email"],
                contact_phone=row["contact_phone"],
            )
            break  # A point can only be in one ward

    # --- Tier 2: State Assembly Constituency (State List jurisdiction) ---
    assembly_info = None
    cursor = conn.execute("SELECT * FROM assembly_constituencies")
    for row in cursor.fetchall():
        polygon = shape(json.loads(row["geom_json"]))
        if polygon.contains(point):
            assembly_info = AssemblyInfo(
                id=row["id"],
                ac_number=row["ac_number"],
                ac_name=row["ac_name"],
                mla_name=row["mla_name"],
                party=row["party"],
                fund_allocated=row["fund_allocated"],
                fund_utilized=row["fund_utilized"],
                contact_details=row["contact_details"],
            )
            break  # A point can only be in one AC

    # --- Tier 3: Parliamentary Constituency (Union List jurisdiction) ---
    parliamentary_info = None
    cursor = conn.execute("SELECT * FROM parliamentary_constituencies")
    for row in cursor.fetchall():
        polygon = shape(json.loads(row["geom_json"]))
        if polygon.contains(point):
            parliamentary_info = ParliamentaryInfo(
                id=row["id"],
                pc_number=row["pc_number"],
                pc_name=row["pc_name"],
                mp_name=row["mp_name"],
                party=row["party"],
                fund_allocated=row["fund_allocated"],
                fund_utilized=row["fund_utilized"],
                contact_details=row["contact_details"],
            )
            break  # A point can only be in one PC

    # Did we find at least one tier?
    found = any([ward_info, assembly_info, parliamentary_info])

    # --- Log search for analytics ---
    # Records which boundaries were resolved (or None if outside coverage)
    conn.execute(
        """INSERT INTO users_searches
           (latitude, longitude, resolved_ward, resolved_assembly, resolved_parliamentary)
           VALUES (?, ?, ?, ?, ?)""",
        (
            lat,
            lng,
            ward_info.ward_name if ward_info else None,
            assembly_info.ac_name if assembly_info else None,
            parliamentary_info.pc_name if parliamentary_info else None,
        ),
    )
    conn.commit()
    conn.close()

    return LocateResponse(
        ward=ward_info,
        assembly=assembly_info,
        parliamentary=parliamentary_info,
        coordinates={"lat": lat, "lng": lng},
        found=found,
    )
