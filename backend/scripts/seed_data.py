"""
Seed script - Populates the database with pilot data for Shivajinagar, Pune.

This script initializes the database schema and inserts:
- 4 ward boundary polygons (PMC wards 13-16 in central Pune)
- 1 assembly constituency (Shivajinagar AC #210)
- 1 parliamentary constituency (Pune PC #38)
- 20 civic issues mapped to governance tiers with constitutional references

Geometry is stored as GeoJSON polygons. All coordinates are in WGS84 (EPSG:4326),
using [longitude, latitude] ordering per the GeoJSON spec (RFC 7946).

The ward polygons are approximate rectangles covering ~1km x 1km each.
They tile together to cover the Shivajinagar area (lat 18.515-18.535, lng 73.825-73.855).
The AC polygon encompasses all wards, and the PC polygon covers the entire city.

Run this script once to set up the database:
    python scripts/seed_data.py

It's idempotent - running it again will skip if data already exists.
"""

import sys
import os
import json

# Add backend root to Python path so we can import app modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import init_database, get_connection


def make_polygon_geojson(coords: list) -> str:
    """
    Create a GeoJSON Polygon string from a list of [lng, lat] coordinate pairs.

    GeoJSON requires:
    - Coordinates in [longitude, latitude] order
    - The polygon ring must be closed (first point == last point)
    - Exterior rings are counter-clockwise (we don't enforce this for simplicity)

    Args:
        coords: List of [lng, lat] pairs forming a closed ring

    Returns:
        JSON string representing a GeoJSON Polygon geometry
    """
    return json.dumps({"type": "Polygon", "coordinates": [coords]})


def seed():
    """Main seed function - creates schema and inserts all pilot data."""

    # Ensure tables exist (idempotent)
    init_database()
    conn = get_connection()

    # Skip if already seeded
    count = conn.execute("SELECT COUNT(*) FROM ward_boundaries").fetchone()[0]
    if count > 0:
        print("[seed] Data already seeded. Skipping.")
        conn.close()
        return

    # =========================================================================
    # WARD BOUNDARIES (Local Tier - 74th Amendment)
    #
    # These represent PMC (Pune Municipal Corporation) wards in central Pune.
    # Each ward is approximately 1km x 1km, tiled in a 2x2 grid:
    #
    #   +---+---+
    #   | 14| 15|   <- lat 18.525 to 18.535
    #   +---+---+
    #   | 13| 16|   <- lat 18.515 to 18.525
    #   +---+---+
    #     ^   ^
    #   73.825 73.845
    #
    # =========================================================================
    print("[seed] Inserting ward boundaries (Shivajinagar, Pune)...")

    # Ward 14: Shivajinagar Core (FC Road / Deccan area)
    ward_1_geom = make_polygon_geojson([
        [73.8350, 18.5250],
        [73.8450, 18.5250],
        [73.8450, 18.5350],
        [73.8350, 18.5350],
        [73.8350, 18.5250],  # Close the ring
    ])

    # Ward 15: Model Colony / Deepbungalow Chowk
    ward_2_geom = make_polygon_geojson([
        [73.8450, 18.5250],
        [73.8550, 18.5250],
        [73.8550, 18.5350],
        [73.8450, 18.5350],
        [73.8450, 18.5250],
    ])

    # Ward 13: Law College Road / Erandwane
    ward_3_geom = make_polygon_geojson([
        [73.8250, 18.5150],
        [73.8350, 18.5150],
        [73.8350, 18.5250],
        [73.8250, 18.5250],
        [73.8250, 18.5150],
    ])

    # Ward 16: JM Road / Goodluck Chowk / Deccan Gymkhana
    ward_4_geom = make_polygon_geojson([
        [73.8350, 18.5150],
        [73.8450, 18.5150],
        [73.8450, 18.5250],
        [73.8350, 18.5250],
        [73.8350, 18.5150],
    ])

    wards = [
        # (ward_number, name, corporator, corporation, fund_alloc, fund_util, email, phone, geom)
        (14, "Shivajinagar", "Siddharth Shirole",
         "Pune Municipal Corporation (PMC)",
         25000000.0, 18500000.0,
         "ward14@punecorporation.org", "+91-20-25501414", ward_1_geom),
        (15, "Model Colony", "Anjali Bhosale",
         "Pune Municipal Corporation (PMC)",
         22000000.0, 15200000.0,
         "ward15@punecorporation.org", "+91-20-25501415", ward_2_geom),
        (13, "Erandwane", "Priya Deshpande",
         "Pune Municipal Corporation (PMC)",
         20000000.0, 14800000.0,
         "ward13@punecorporation.org", "+91-20-25501413", ward_3_geom),
        (16, "Deccan Gymkhana", "Rajesh Patil",
         "Pune Municipal Corporation (PMC)",
         23000000.0, 17100000.0,
         "ward16@punecorporation.org", "+91-20-25501416", ward_4_geom),
    ]

    conn.executemany(
        """INSERT INTO ward_boundaries
           (ward_number, ward_name, corporator_name, corporation_name,
            fund_allocated, fund_utilized, contact_email, contact_phone, geom_json)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        wards,
    )

    # =========================================================================
    # ASSEMBLY CONSTITUENCY (State Tier - State List)
    #
    # Shivajinagar AC #210 covers a larger area encompassing all 4 wards above.
    # In reality, one AC contains multiple wards (typically 4-6 wards per AC).
    # =========================================================================
    print("[seed] Inserting assembly constituency (Shivajinagar AC)...")

    ac_geom = make_polygon_geojson([
        [73.8200, 18.5100],
        [73.8600, 18.5100],
        [73.8600, 18.5400],
        [73.8200, 18.5400],
        [73.8200, 18.5100],
    ])

    conn.execute(
        """INSERT INTO assembly_constituencies
           (ac_number, ac_name, mla_name, party, fund_allocated, fund_utilized,
            contact_details, geom_json)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            210, "Shivajinagar", "Siddharth Shirole", "BJP",
            150000000.0, 98000000.0,
            "Office: 45 FC Road, Shivajinagar, Pune 411005. "
            "Phone: +91-20-25530210. Email: mla.shivajinagar@maharashtra.gov.in",
            ac_geom,
        ),
    )

    # =========================================================================
    # PARLIAMENTARY CONSTITUENCY (National Tier - Union List)
    #
    # Pune PC #38 covers the entire city. One PC typically contains 6 ACs.
    # The polygon here covers a wide area from Kothrud to Hadapsar.
    # =========================================================================
    print("[seed] Inserting parliamentary constituency (Pune PC)...")

    pc_geom = make_polygon_geojson([
        [73.7800, 18.4800],
        [73.9200, 18.4800],
        [73.9200, 18.5800],
        [73.7800, 18.5800],
        [73.7800, 18.4800],
    ])

    conn.execute(
        """INSERT INTO parliamentary_constituencies
           (pc_number, pc_name, mp_name, party, fund_allocated, fund_utilized,
            contact_details, geom_json)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            38, "Pune", "Girish Bapat", "BJP",
            500000000.0, 320000000.0,
            "Office: 12 Ganeshkhind Road, Pune 411007. "
            "Phone: +91-20-25888038. Email: mp.pune@sansad.nic.in",
            pc_geom,
        ),
    )

    # =========================================================================
    # RESPONSIBILITY MATRIX (Issue Routing)
    #
    # Maps civic issues to the tier responsible per the Constitution.
    # Format: (keyword, tier, constitutional_reference)
    #
    # Sources:
    # - Local: 74th Amendment, Schedule 12 (18 entries for municipalities)
    # - State: Constitution Schedule 7, State List
    # - National: Constitution Schedule 7, Union List
    # - Concurrent: shared between State and Centre (attributed to State here
    #   since state is the implementation layer citizens interact with)
    # =========================================================================
    print("[seed] Inserting responsibility matrix...")

    issues = [
        # --- LOCAL TIER (74th Amendment, Schedule 12) ---
        ("pothole", "local",
         "74th Amendment, Schedule 12, Entry 3 - Roads and bridges"),
        ("stray dog", "local",
         "74th Amendment, Schedule 12, Entry 11 - Cattle pounds, prevention of cruelty to animals"),
        ("stray animals", "local",
         "74th Amendment, Schedule 12, Entry 11 - Cattle pounds, prevention of cruelty to animals"),
        ("water shortage", "local",
         "74th Amendment, Schedule 12, Entry 5 - Water supply (domestic, industrial, commercial)"),
        ("streetlight", "local",
         "74th Amendment, Schedule 12, Entry 10 - Street lighting, parking lots, bus stops"),
        ("garbage", "local",
         "74th Amendment, Schedule 12, Entry 6 - Public health, sanitation, solid waste management"),
        ("sewage", "local",
         "74th Amendment, Schedule 12, Entry 5 - Water supply and sewage disposal"),
        ("encroachment", "local",
         "74th Amendment, Schedule 12, Entry 2 - Land use regulation and building construction"),

        # --- STATE TIER (State List / Concurrent List) ---
        ("policing", "state",
         "Constitution, Seventh Schedule, State List, Entry 2 - Police and public order"),
        ("crime", "state",
         "Constitution, Seventh Schedule, State List, Entry 1 - Public order"),
        ("hospital", "state",
         "Constitution, Seventh Schedule, State List, Entry 6 - Public health and hospitals"),
        ("school", "state",
         "Constitution, Seventh Schedule, Concurrent List, Entry 25 - Education"),
        ("land dispute", "state",
         "Constitution, Seventh Schedule, State List, Entry 18 - Land (rights, tenures, rent)"),
        ("electricity", "state",
         "Constitution, Seventh Schedule, Concurrent List, Entry 38 - Electricity"),

        # --- NATIONAL TIER (Union List) ---
        ("railway", "national",
         "Constitution, Seventh Schedule, Union List, Entry 22 - Railways"),
        ("highway", "national",
         "Constitution, Seventh Schedule, Union List, Entry 23 - Highways declared national"),
        ("passport", "national",
         "Constitution, Seventh Schedule, Union List, Entry 19 - Citizenship and naturalization"),
        ("telecom", "national",
         "Constitution, Seventh Schedule, Union List, Entry 31 - Posts and telegraphs, telephones"),
        ("defence", "national",
         "Constitution, Seventh Schedule, Union List, Entry 1 - Defence of India"),
        ("income tax", "national",
         "Constitution, Seventh Schedule, Union List, Entry 82 - Taxes on income"),
    ]

    conn.executemany(
        """INSERT INTO responsibility_matrix
           (issue_keyword, tier_responsible, constitutional_reference)
           VALUES (?, ?, ?)""",
        issues,
    )

    conn.commit()
    conn.close()

    print("[seed] Database seeded successfully with Pune pilot data.")
    print(f"  - {len(wards)} ward boundaries")
    print("  - 1 assembly constituency")
    print("  - 1 parliamentary constituency")
    print(f"  - {len(issues)} responsibility matrix entries")


if __name__ == "__main__":
    seed()
