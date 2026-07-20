/**
 * Main Page - Doors of Democracy Single-Page Application.
 *
 * This is the entire user-facing interface. It contains:
 *
 * 1. HEADER: Branding + live "data points mapped" counter
 *
 * 2. LOCATION INPUT: Two ways to provide coordinates:
 *    - "Use My Location" button (browser Geolocation API)
 *    - Manual lat/lng text inputs with a "Locate" submit button
 *
 * 3. ISSUE ROUTER: Interactive tag array of civic issues.
 *    Clicking a tag dims non-responsible tier cards and highlights the responsible one.
 *    Data comes from GET /api/v1/issues (responsibility_matrix table).
 *
 * 4. THREE TIER CARDS: One per governance level:
 *    - 01. Local Ward (green) - Corporator, 74th Amendment
 *    - 02. State Assembly (blue) - MLA, State List
 *    - 03. National Parliament (purple) - MP, Union List
 *    Each card shows: representative name, metadata, fund utilization bar, legal mandates.
 *
 * Data flow:
 *   User enters coords -> POST /api/v1/locate -> populate tier cards
 *   User clicks issue tag -> dim/highlight cards based on tier_responsible field
 *
 * No routing, no state management library - this is a single page with useState hooks.
 */

"use client";

import { useState, useEffect } from "react";
import {
  MapPin,
  Navigation,
  AlertCircle,
  Building2,
  Landmark,
  Globe2,
  Search,
  Loader2,
  Activity,
} from "lucide-react";

// ============================================================================
// CONFIGURATION
// ============================================================================

/** Backend API URL - set via environment variable or default to local dev server */
const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// ============================================================================
// TYPE DEFINITIONS
// These mirror the Pydantic response models from the backend.
// ============================================================================

interface WardInfo {
  id: number;
  ward_number: number;
  ward_name: string;
  corporator_name: string;
  corporation_name: string;
  fund_allocated: number;
  fund_utilized: number;
  contact_email: string | null;
  contact_phone: string | null;
  mandates: string[]; // Constitutional mandates from 74th Amendment
}

interface AssemblyInfo {
  id: number;
  ac_number: number;
  ac_name: string;
  mla_name: string;
  party: string;
  fund_allocated: number;
  fund_utilized: number;
  contact_details: string | null;
  mandates: string[]; // State List mandates
}

interface ParliamentaryInfo {
  id: number;
  pc_number: number;
  pc_name: string;
  mp_name: string;
  party: string;
  fund_allocated: number;
  fund_utilized: number;
  contact_details: string | null;
  mandates: string[]; // Union List mandates
}

interface LocateResponse {
  ward: WardInfo | null;
  assembly: AssemblyInfo | null;
  parliamentary: ParliamentaryInfo | null;
  coordinates: { lat: number; lng: number };
  found: boolean;
}

interface IssueItem {
  issue_keyword: string;
  tier_responsible: string; // "local" | "state" | "national"
  constitutional_reference: string;
  description: string;
}

// ============================================================================
// UTILITY FUNCTIONS
// ============================================================================

/**
 * Format INR amounts into human-readable strings.
 * 1 Crore = 10,000,000. 1 Lakh = 100,000.
 * These are the standard Indian numerical groupings.
 */
function formatCurrency(amount: number): string {
  if (amount >= 10000000) {
    return `${(amount / 10000000).toFixed(1)} Cr`;
  }
  if (amount >= 100000) {
    return `${(amount / 100000).toFixed(1)} L`;
  }
  return amount.toLocaleString("en-IN");
}

// ============================================================================
// REUSABLE COMPONENTS
// ============================================================================

/**
 * Fund utilization progress bar.
 * Shows what percentage of allocated funds have been spent.
 * Color matches the tier (green for local, blue for state, purple for national).
 */
function ProgressBar({
  allocated,
  utilized,
  color,
}: {
  allocated: number;
  utilized: number;
  color: string;
}) {
  const percentage = allocated > 0 ? (utilized / allocated) * 100 : 0;
  return (
    <div className="mt-3">
      <div className="flex justify-between text-xs font-mono text-gray-400 mb-1">
        <span>Fund Utilized: {formatCurrency(utilized)}</span>
        <span>{percentage.toFixed(0)}%</span>
      </div>
      <div className="progress-bar">
        <div
          className={`progress-bar-fill ${color}`}
          style={{ width: `${percentage}%` }}
        />
      </div>
      <div className="text-xs font-mono text-gray-500 mt-1">
        of {formatCurrency(allocated)} allocated
      </div>
    </div>
  );
}

// ============================================================================
// MAIN PAGE COMPONENT
// ============================================================================

export default function HomePage() {
  // --- State ---
  const [coordinates, setCoordinates] = useState({ lat: "", lng: "" });
  const [result, setResult] = useState<LocateResponse | null>(null);
  const [issues, setIssues] = useState<IssueItem[]>([]);
  const [activeIssue, setActiveIssue] = useState<IssueItem | null>(null);
  const [loading, setLoading] = useState(false);
  const [geoLoading, setGeoLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [searchCount, setSearchCount] = useState(847); // Seed value for display

  // Fetch all issues on mount - populates the interactive tag array
  useEffect(() => {
    fetchIssues();
  }, []);

  // --- API Calls ---

  /** Fetch all civic issues from the responsibility matrix for the tag array. */
  async function fetchIssues() {
    try {
      const res = await fetch(`${API_URL}/api/v1/issues`);
      if (res.ok) {
        const data = await res.json();
        setIssues(data.issues);
      }
    } catch {
      // Graceful degradation: show placeholder tags if API is unreachable
    }
  }

  /**
   * Core locate function - sends coordinates to the backend and populates tier cards.
   * Called by both the GPS button and the manual form submission.
   */
  async function handleLocate(lat: number, lng: number) {
    setLoading(true);
    setError(null);
    setActiveIssue(null); // Clear issue highlighting when doing a new search

    try {
      const res = await fetch(`${API_URL}/api/v1/locate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ lat, lng }),
      });

      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || "Location query failed");
      }

      const data: LocateResponse = await res.json();
      setResult(data);
      setSearchCount((prev) => prev + 1);

      if (!data.found) {
        setError(
          "No boundaries found for this location. Try coordinates within Shivajinagar, Pune (pilot area)."
        );
      }
    } catch (err: any) {
      setError(err.message || "Failed to connect to the API");
    } finally {
      setLoading(false);
    }
  }

  // --- Event Handlers ---

  /** Manual form submission - validates inputs then calls handleLocate. */
  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const lat = parseFloat(coordinates.lat);
    const lng = parseFloat(coordinates.lng);

    if (isNaN(lat) || isNaN(lng)) {
      setError("Please enter valid coordinates");
      return;
    }
    if (lat < -90 || lat > 90 || lng < -180 || lng > 180) {
      setError("Coordinates out of valid range");
      return;
    }

    handleLocate(lat, lng);
  }

  /** GPS button - uses browser Geolocation API then auto-submits. */
  function handleGPS() {
    if (!navigator.geolocation) {
      setError("Geolocation is not supported by your browser");
      return;
    }

    setGeoLoading(true);
    setError(null);

    navigator.geolocation.getCurrentPosition(
      (position) => {
        const lat = position.coords.latitude;
        const lng = position.coords.longitude;
        // Fill the input fields so user can see what coordinates were used
        setCoordinates({ lat: lat.toFixed(6), lng: lng.toFixed(6) });
        setGeoLoading(false);
        handleLocate(lat, lng);
      },
      () => {
        setGeoLoading(false);
        setError(
          "Location access denied. Use manual coordinates instead. Try: 18.5300, 73.8400 (Shivajinagar, Pune)"
        );
      },
      { enableHighAccuracy: true, timeout: 10000 }
    );
  }

  /**
   * Issue tag click handler.
   * Toggle: clicking an active tag deselects it; clicking a new tag selects it.
   * When active, the tier cards dim/highlight based on tier_responsible.
   */
  function handleIssueClick(issue: IssueItem) {
    if (activeIssue?.issue_keyword === issue.issue_keyword) {
      setActiveIssue(null); // Deselect on second click
    } else {
      setActiveIssue(issue);
    }
  }

  /**
   * Determine the highlight CSS class for a tier card.
   * - No active issue: no special class (all cards shown equally)
   * - Active issue matches this tier: "tier-card-active" (scale up, glow)
   * - Active issue doesn't match: "tier-card-dimmed" (fade out, scale down)
   */
  function getTierHighlight(tier: "local" | "state" | "national"): string {
    if (!activeIssue) return "";
    if (activeIssue.tier_responsible === tier) return "tier-card-active";
    return "tier-card-dimmed";
  }

  // --- Render ---

  return (
    <main className="min-h-screen">
      {/* ================================================================
          HEADER - Branding + live data counter
          ================================================================ */}
      <header className="border-b border-gray-800 px-6 py-4">
        <div className="max-w-6xl mx-auto flex items-center justify-between">
          <div>
            <h1 className="text-lg font-bold tracking-tight">
              Doors of Democracy
            </h1>
            <p className="text-xs text-gray-400 font-mono mt-0.5">
              Your Ward. Your Leader. Your Mandate.
            </p>
          </div>
          {/* Live counter - increments on each successful locate query */}
          <div className="flex items-center gap-2 text-xs font-mono text-gray-500">
            <Activity className="w-3 h-3 text-civic-accent" />
            <span>
              <span className="text-civic-accent font-semibold">
                {searchCount.toLocaleString()}
              </span>{" "}
              data points mapped
            </span>
          </div>
        </div>
      </header>

      <div className="max-w-6xl mx-auto px-6 py-8">
        {/* ================================================================
            LOCATION INPUT SECTION
            Two input methods: GPS button (primary) + manual lat/lng (fallback)
            ================================================================ */}
        <section className="mb-10">
          <div className="flex flex-col sm:flex-row gap-4 items-start">
            {/* GPS Button - Primary action, most prominent */}
            <button
              onClick={handleGPS}
              disabled={geoLoading}
              className="flex items-center gap-2 px-5 py-3 bg-civic-white text-civic-black 
                         font-semibold text-sm rounded-lg hover:bg-gray-200 transition-colors
                         disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {geoLoading ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Navigation className="w-4 h-4" />
              )}
              Use My Location
            </button>

            {/* Manual coordinate input - fallback for denied GPS or desktop testing */}
            <form
              onSubmit={handleSubmit}
              className="flex flex-col sm:flex-row gap-2 flex-1"
            >
              <div className="flex gap-2 flex-1">
                <input
                  type="text"
                  placeholder="Latitude (e.g. 18.5300)"
                  value={coordinates.lat}
                  onChange={(e) =>
                    setCoordinates((c) => ({ ...c, lat: e.target.value }))
                  }
                  className="flex-1 px-4 py-3 bg-gray-900 border border-gray-700 rounded-lg
                             text-sm font-mono text-civic-white placeholder-gray-500
                             focus:outline-none focus:border-civic-accent"
                />
                <input
                  type="text"
                  placeholder="Longitude (e.g. 73.8400)"
                  value={coordinates.lng}
                  onChange={(e) =>
                    setCoordinates((c) => ({ ...c, lng: e.target.value }))
                  }
                  className="flex-1 px-4 py-3 bg-gray-900 border border-gray-700 rounded-lg
                             text-sm font-mono text-civic-white placeholder-gray-500
                             focus:outline-none focus:border-civic-accent"
                />
              </div>
              <button
                type="submit"
                disabled={loading}
                className="flex items-center gap-2 px-5 py-3 bg-gray-800 border border-gray-600
                           text-sm font-medium rounded-lg hover:bg-gray-700 transition-colors
                           disabled:opacity-50"
              >
                {loading ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Search className="w-4 h-4" />
                )}
                Locate
              </button>
            </form>
          </div>

          {/* Hint text showing valid coordinate range for the pilot area */}
          <p className="text-xs text-gray-500 mt-3 font-mono">
            Pilot area: Shivajinagar, Pune. Try coordinates between lat 18.515 -
            18.535 and lng 73.825 - 73.855
          </p>

          {/* Error banner - shown on API errors or invalid input */}
          {error && (
            <div className="mt-4 flex items-start gap-2 text-sm text-red-400 bg-red-950/30 border border-red-900 rounded-lg px-4 py-3">
              <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" />
              <span>{error}</span>
            </div>
          )}
        </section>

        {/* ================================================================
            ISSUE ROUTER - Interactive tag array
            
            Each tag represents a civic problem. Clicking one:
            1. Highlights the responsible tier card (scale up, full opacity)
            2. Dims the non-responsible tier cards (scale down, 30% opacity)
            3. Shows the constitutional reference below the tags
            ================================================================ */}
        <section className="mb-8">
          <h2 className="text-xs font-mono text-gray-400 uppercase tracking-widest mb-3">
            Issue Router - Who handles what?
          </h2>
          <div className="flex flex-wrap gap-2">
            {issues.length > 0 ? (
              // Render live data from API
              issues.map((issue) => (
                <button
                  key={issue.issue_keyword}
                  onClick={() => handleIssueClick(issue)}
                  className={`issue-tag ${
                    activeIssue?.issue_keyword === issue.issue_keyword
                      ? "issue-tag-active"
                      : ""
                  }`}
                >
                  {issue.issue_keyword}
                </button>
              ))
            ) : (
              // Placeholder tags shown before API responds (or if API is down)
              <>
                {[
                  "pothole",
                  "stray animals",
                  "water shortage",
                  "streetlight",
                  "garbage",
                  "policing",
                  "hospital",
                  "railway",
                ].map((tag) => (
                  <span key={tag} className="issue-tag opacity-50">
                    {tag}
                  </span>
                ))}
              </>
            )}
          </div>

          {/* Constitutional reference panel - shown when an issue tag is active */}
          {activeIssue && (
            <div className="mt-4 px-4 py-3 bg-gray-900 border border-civic-accent/30 rounded-lg">
              <p className="text-sm text-civic-accent font-semibold">
                Responsible tier:{" "}
                <span className="uppercase">{activeIssue.tier_responsible}</span>
              </p>
              <p className="text-xs text-gray-400 font-mono mt-1">
                {activeIssue.constitutional_reference}
              </p>
            </div>
          )}
        </section>

        {/* ================================================================
            THREE TIER CARDS - Governance levels
            
            Grid layout: 1 column on mobile, 3 columns on desktop.
            Each card shows the representative's data when result is available,
            or a placeholder prompting the user to enter their location.
            ================================================================ */}
        <section className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* --- TIER 1: Local Ward (74th Amendment) --- */}
          <div
            className={`tier-card border-civic-local/30 ${getTierHighlight("local")}`}
          >
            <div className="flex items-center gap-2 mb-4">
              <Building2 className="w-5 h-5 text-civic-local" />
              <span className="text-xs font-mono text-civic-local uppercase tracking-widest">
                01. Local Ward
              </span>
            </div>

            {result?.ward ? (
              <div>
                <h3 className="text-xl font-bold">
                  {result.ward.corporator_name}
                </h3>
                <p className="text-sm text-gray-400 mt-1">
                  Ward {result.ward.ward_number} - {result.ward.ward_name}
                </p>
                <p className="text-xs text-gray-500 font-mono mt-1">
                  {result.ward.corporation_name}
                </p>

                {result.ward.contact_email && (
                  <p className="text-xs text-gray-500 mt-2">
                    {result.ward.contact_email}
                  </p>
                )}
                {result.ward.contact_phone && (
                  <p className="text-xs text-gray-500">
                    {result.ward.contact_phone}
                  </p>
                )}

                <ProgressBar
                  allocated={result.ward.fund_allocated}
                  utilized={result.ward.fund_utilized}
                  color="bg-civic-local"
                />

                {/* Constitutional mandates - Schedule 12 subjects */}
                <div className="mt-4">
                  <p className="text-xs font-mono text-gray-500 uppercase tracking-wider mb-2">
                    Legal Mandates
                  </p>
                  <ul className="space-y-1">
                    {result.ward.mandates.map((m, i) => (
                      <li
                        key={i}
                        className="text-xs text-gray-400 flex items-start gap-1.5"
                      >
                        <span className="text-civic-local mt-0.5">-</span>
                        <span>{m}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            ) : (
              <div className="text-gray-600 text-sm">
                <MapPin className="w-8 h-8 mb-2 opacity-30" />
                <p>Enter your location to find your Ward Corporator</p>
                <p className="text-xs text-gray-700 mt-2 font-mono">
                  74th Amendment jurisdiction
                </p>
              </div>
            )}
          </div>

          {/* --- TIER 2: State Assembly (State List) --- */}
          <div
            className={`tier-card border-civic-state/30 ${getTierHighlight("state")}`}
          >
            <div className="flex items-center gap-2 mb-4">
              <Landmark className="w-5 h-5 text-civic-state" />
              <span className="text-xs font-mono text-civic-state uppercase tracking-widest">
                02. State Assembly
              </span>
            </div>

            {result?.assembly ? (
              <div>
                <h3 className="text-xl font-bold">
                  {result.assembly.mla_name}
                </h3>
                <p className="text-sm text-gray-400 mt-1">
                  AC {result.assembly.ac_number} - {result.assembly.ac_name}
                </p>
                <p className="text-xs text-gray-500 font-mono mt-1">
                  {result.assembly.party}
                </p>

                {result.assembly.contact_details && (
                  <p className="text-xs text-gray-500 mt-2 line-clamp-2">
                    {result.assembly.contact_details}
                  </p>
                )}

                <ProgressBar
                  allocated={result.assembly.fund_allocated}
                  utilized={result.assembly.fund_utilized}
                  color="bg-civic-state"
                />

                {/* Constitutional mandates - State List subjects */}
                <div className="mt-4">
                  <p className="text-xs font-mono text-gray-500 uppercase tracking-wider mb-2">
                    Legal Mandates
                  </p>
                  <ul className="space-y-1">
                    {result.assembly.mandates.map((m, i) => (
                      <li
                        key={i}
                        className="text-xs text-gray-400 flex items-start gap-1.5"
                      >
                        <span className="text-civic-state mt-0.5">-</span>
                        <span>{m}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            ) : (
              <div className="text-gray-600 text-sm">
                <MapPin className="w-8 h-8 mb-2 opacity-30" />
                <p>Enter your location to find your MLA</p>
                <p className="text-xs text-gray-700 mt-2 font-mono">
                  State List jurisdiction
                </p>
              </div>
            )}
          </div>

          {/* --- TIER 3: National Parliament (Union List) --- */}
          <div
            className={`tier-card border-civic-national/30 ${getTierHighlight("national")}`}
          >
            <div className="flex items-center gap-2 mb-4">
              <Globe2 className="w-5 h-5 text-civic-national" />
              <span className="text-xs font-mono text-civic-national uppercase tracking-widest">
                03. National Parliament
              </span>
            </div>

            {result?.parliamentary ? (
              <div>
                <h3 className="text-xl font-bold">
                  {result.parliamentary.mp_name}
                </h3>
                <p className="text-sm text-gray-400 mt-1">
                  PC {result.parliamentary.pc_number} -{" "}
                  {result.parliamentary.pc_name}
                </p>
                <p className="text-xs text-gray-500 font-mono mt-1">
                  {result.parliamentary.party}
                </p>

                {result.parliamentary.contact_details && (
                  <p className="text-xs text-gray-500 mt-2 line-clamp-2">
                    {result.parliamentary.contact_details}
                  </p>
                )}

                <ProgressBar
                  allocated={result.parliamentary.fund_allocated}
                  utilized={result.parliamentary.fund_utilized}
                  color="bg-civic-national"
                />

                {/* Constitutional mandates - Union List subjects */}
                <div className="mt-4">
                  <p className="text-xs font-mono text-gray-500 uppercase tracking-wider mb-2">
                    Legal Mandates
                  </p>
                  <ul className="space-y-1">
                    {result.parliamentary.mandates.map((m, i) => (
                      <li
                        key={i}
                        className="text-xs text-gray-400 flex items-start gap-1.5"
                      >
                        <span className="text-civic-national mt-0.5">-</span>
                        <span>{m}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            ) : (
              <div className="text-gray-600 text-sm">
                <MapPin className="w-8 h-8 mb-2 opacity-30" />
                <p>Enter your location to find your MP</p>
                <p className="text-xs text-gray-700 mt-2 font-mono">
                  Union List jurisdiction
                </p>
              </div>
            )}
          </div>
        </section>

        {/* ================================================================
            FOOTER
            ================================================================ */}
        <footer className="mt-16 pt-6 border-t border-gray-800 text-center">
          <p className="text-xs text-gray-600 font-mono">
            Doors of Democracy - Open civic data infrastructure. Constitutional
            jurisdictions mapped via 73rd & 74th Amendments.
          </p>
        </footer>
      </div>
    </main>
  );
}
