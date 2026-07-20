"""
Database layer - SQLite with GeoJSON geometry storage.

Why SQLite instead of PostGIS?
- Zero configuration: no database server to install or manage
- Single file: the entire database lives at backend/data/democracy.db
- Portable: works on Windows/Mac/Linux without compiled extensions
- Good enough for a pilot with <100 boundary polygons

The tradeoff: spatial queries use Shapely in Python (iterate rows, check containment)
rather than database-level spatial indexes. This is fine for small datasets but would
need PostGIS for production with thousands of boundaries.

Schema overview:
- ward_boundaries: Local governance (74th Amendment) - Corporator level
- assembly_constituencies: State governance - MLA level
- parliamentary_constituencies: National governance - MP level
- responsibility_matrix: Maps civic issues to responsible governance tier
- users_searches: Analytics log of every location lookup
"""

import sqlite3
from pathlib import Path

# Database file lives in backend/data/ directory (auto-created)
DB_DIR = Path(__file__).parent.parent / "data"
DB_PATH = DB_DIR / "democracy.db"


def get_db_path() -> Path:
    """Ensure the data directory exists and return the database file path."""
    DB_DIR.mkdir(parents=True, exist_ok=True)
    return DB_PATH


def get_connection() -> sqlite3.Connection:
    """
    Create a new SQLite connection with sensible defaults.

    - Row factory: access columns by name (row["ward_name"]) instead of index
    - WAL mode: allows concurrent reads while writing (better for a web server)
    - Foreign keys: enforce referential integrity
    """
    conn = sqlite3.connect(str(get_db_path()))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_database():
    """
    Create all tables if they don't already exist.

    Called on app startup (via FastAPI lifespan event) and also by the seed script.
    Uses IF NOT EXISTS so it's safe to call repeatedly.

    Geometry is stored as a TEXT column containing GeoJSON - Shapely parses it
    at query time for point-in-polygon checks.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.executescript("""
        -- Local tier: Municipal ward boundaries
        -- Each ward has one Corporator responsible for local civic issues
        -- Governed by 74th Constitutional Amendment (urban local bodies)
        CREATE TABLE IF NOT EXISTS ward_boundaries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ward_number INTEGER NOT NULL,
            ward_name TEXT NOT NULL,
            corporator_name TEXT NOT NULL,
            corporation_name TEXT NOT NULL,
            fund_allocated REAL DEFAULT 0.0,
            fund_utilized REAL DEFAULT 0.0,
            contact_email TEXT,
            contact_phone TEXT,
            geom_json TEXT NOT NULL  -- GeoJSON Polygon, SRID 4326 (WGS84)
        );

        -- State tier: Assembly constituency boundaries
        -- Each AC has one MLA (Member of Legislative Assembly)
        -- Handles State List subjects: police, health, education, etc.
        CREATE TABLE IF NOT EXISTS assembly_constituencies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ac_number INTEGER NOT NULL,
            ac_name TEXT NOT NULL,
            mla_name TEXT NOT NULL,
            party TEXT NOT NULL,
            fund_allocated REAL DEFAULT 0.0,
            fund_utilized REAL DEFAULT 0.0,
            contact_details TEXT,
            geom_json TEXT NOT NULL  -- GeoJSON Polygon, SRID 4326 (WGS84)
        );

        -- National tier: Parliamentary constituency boundaries
        -- Each PC has one MP (Member of Parliament)
        -- Handles Union List subjects: railways, defence, telecom, etc.
        CREATE TABLE IF NOT EXISTS parliamentary_constituencies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pc_number INTEGER NOT NULL,
            pc_name TEXT NOT NULL,
            mp_name TEXT NOT NULL,
            party TEXT NOT NULL,
            fund_allocated REAL DEFAULT 0.0,
            fund_utilized REAL DEFAULT 0.0,
            contact_details TEXT,
            geom_json TEXT NOT NULL  -- GeoJSON Polygon, SRID 4326 (WGS84)
        );

        -- Issue routing lookup table
        -- Maps civic keywords to the governance tier responsible per the Constitution
        -- Source: Schedule 7 (Union/State/Concurrent lists) + 73rd/74th Amendments
        CREATE TABLE IF NOT EXISTS responsibility_matrix (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            issue_keyword TEXT NOT NULL,
            tier_responsible TEXT NOT NULL,  -- 'local', 'state', or 'national'
            constitutional_reference TEXT NOT NULL
        );

        -- Analytics: every location search gets logged here
        -- Useful for understanding which areas get the most civic engagement
        CREATE TABLE IF NOT EXISTS users_searches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            resolved_ward TEXT,
            resolved_assembly TEXT,
            resolved_parliamentary TEXT,
            searched_at TEXT DEFAULT (datetime('now'))
        );

        -- Index for fast keyword lookups in the issue router
        CREATE INDEX IF NOT EXISTS idx_issue_keyword
            ON responsibility_matrix(issue_keyword);
    """)

    conn.commit()
    conn.close()
    print(f"[init_db] Database initialized at {DB_PATH}")
