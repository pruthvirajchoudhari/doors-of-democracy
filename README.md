# Doors of Democracy

**Your Ward. Your Leader. Your Mandate.**

A hyper-local civic tech dashboard that routes citizens to their exact political representatives across India's 3 tiers of governance - Ward Corporator, MLA, and MP - using geospatial point-in-polygon queries. Built as a minimalist, data-first alternative inspired by [ForThePeople.in](https://forthepeople.in/en).

---

## How It Works

1. User provides their latitude/longitude (via GPS or manual input)
2. Backend runs a spatial query: "which polygon (ward/constituency) contains this point?"
3. Returns the exact representative for each governance tier, their fund utilization, and constitutional mandates
4. An "Issue Router" maps civic problems (pothole, policing, railway) to the correct tier based on the 73rd/74th Constitutional Amendments

---

## Prerequisites

- **Python 3.11+** (backend)
- **Node.js 18+** and npm (frontend)
- No database setup needed - uses SQLite (auto-created on first run)

---

## Setup & Run

### Step 1: Backend

```bash
cd backend
pip install -r requirements.txt
python scripts/seed_data.py
uvicorn app.main:app --reload --port 8000
```

This will:
- Create `backend/data/democracy.db` (SQLite database)
- Seed it with 4 ward boundaries, 1 assembly constituency, 1 parliamentary constituency, and 20 civic issues
- Start the API server at http://localhost:8000

Verify it works:
```bash
curl -X POST http://localhost:8000/api/v1/locate -H "Content-Type: application/json" -d "{\"lat\": 18.53, \"lng\": 73.84}"
```

### Step 2: Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000 in your browser.

---

## Project Structure

```
DoorsOfDemocracy/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app entry point
│   │   ├── config.py            # Application settings (CORS, host, port)
│   │   ├── database.py          # SQLite connection + schema creation
│   │   ├── routers/
│   │   │   ├── locate.py        # POST /api/v1/locate endpoint
│   │   │   └── issues.py        # GET /api/v1/route-issue, GET /api/v1/issues
│   │   ├── services/
│   │   │   ├── locate_service.py  # Shapely point-in-polygon spatial logic
│   │   │   └── issue_service.py   # Issue-to-tier routing logic
│   │   └── schemas/
│   │       ├── locate.py        # Request/response models (with mandate data)
│   │       └── issues.py        # Issue routing models
│   ├── scripts/
│   │   └── seed_data.py         # Seeds database with Pune pilot data
│   └── requirements.txt
└── frontend/
    ├── src/app/
    │   ├── layout.tsx           # Root layout (dark theme, fonts)
    │   ├── globals.css          # Tailwind + custom component classes
    │   └── page.tsx             # Main SPA (location input, issue router, tier cards)
    ├── tailwind.config.ts       # Custom civic color palette
    ├── package.json
    └── next.config.js
```

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/locate` | Resolve lat/lng to 3-tier representatives |
| GET | `/api/v1/route-issue?query=pothole` | Route a civic issue to responsible tier |
| GET | `/api/v1/issues` | List all issues in the responsibility matrix |
| GET | `/health` | Health check |
| GET | `/docs` | Interactive Swagger UI |

### Example: Locate Representatives

```json
// POST /api/v1/locate
// Request:
{ "lat": 18.53, "lng": 73.84 }

// Response:
{
  "ward": {
    "ward_number": 14,
    "ward_name": "Shivajinagar",
    "corporator_name": "Siddharth Shirole",
    "corporation_name": "Pune Municipal Corporation (PMC)",
    "fund_allocated": 25000000.0,
    "fund_utilized": 18500000.0,
    "mandates": ["Roads, bridges, and footpaths (74th Amendment, Schedule 12, Entry 3)", ...]
  },
  "assembly": { ... },
  "parliamentary": { ... },
  "found": true
}
```

---

## Pilot Data (Shivajinagar, Pune)

The seed script populates boundaries for central Pune. Test with these coordinates:

| Location | Latitude | Longitude |
|----------|----------|-----------|
| Shivajinagar (FC Road) | 18.5300 | 73.8400 |
| Model Colony | 18.5300 | 73.8500 |
| Erandwane (Law College Road) | 18.5200 | 73.8300 |
| Deccan Gymkhana (JM Road) | 18.5200 | 73.8400 |

---

## Architecture Notes

- **Spatial queries** use Shapely's `polygon.contains(point)` - pure Python, no PostGIS required
- **Geometry storage** is GeoJSON text in SQLite (not binary). Each row has a `geom_json` column
- **Constitutional mandates** are hardcoded in the schema response models since they don't change per-representative - they're tier-level legal facts from Schedule 7 and the 73rd/74th Amendments
- **Fund data** is seeded as mock values in INR. In production, this would come from MPLADS/ward fund APIs
- **Search logging** records every lookup in `users_searches` for analytics

---

## Tech Stack

| Layer | Technology | Why |
|-------|-----------|-----|
| Frontend | Next.js 14 + Tailwind CSS | App Router, server components, zero-config |
| Icons | Lucide React | Consistent, tree-shakeable icon set |
| Backend | FastAPI | Async, auto-docs, Pydantic validation |
| Spatial | Shapely | Pure Python geometry (no C deps on Windows) |
| Database | SQLite | Zero-config, single file, good enough for pilot |
| Validation | Pydantic v2 | Type-safe request/response models |
