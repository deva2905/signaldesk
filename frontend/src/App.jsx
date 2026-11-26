import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Clock,
  MapPin,
  Radio,
  RefreshCw,
  Search,
} from "lucide-react";
import EventMap from "./components/EventMap";
import EventDrawer from "./components/EventDrawer";
import { fetchEvents, fetchMetrics, triggerPipeline } from "./services/api";

const CATEGORIES = [
  "All",
  "Flood",
  "Traffic",
  "Power Outage",
  "Water Supply",
  "Crime / Security",
  "Infrastructure",
  "Weather",
  "Other",
];

const SEVERITIES = ["All", "High", "Medium", "Low"];

export default function App() {
  const [events, setEvents] = useState([]);
  const [metrics, setMetrics] = useState(null);
  const [category, setCategory] = useState("All");
  const [severity, setSeverity] = useState("All");
  const [search, setSearch] = useState("");
  const [selectedEvent, setSelectedEvent] = useState(null);

  const [loading, setLoading] = useState(true);
  const [ingesting, setIngesting] = useState(false);
  const [statusMessage, setStatusMessage] = useState("");
  const [error, setError] = useState("");

  const loadData = useCallback(async () => {
    setError("");
    try {
      const [evData, metData] = await Promise.all([
        fetchEvents({ category, severity, search }),
        fetchMetrics(),
      ]);
      setEvents(evData);
      setMetrics(metData);
    } catch (err) {
      setError("Could not reach backend API. Make sure FastAPI is running.");
    } finally {
      setLoading(false);
    }
  }, [category, severity, search]);

  useEffect(() => {
    const timer = setTimeout(() => {
      loadData();
    }, 200);
    return () => clearTimeout(timer);
  }, [loadData]);

  async function handleIngest() {
    setIngesting(true);
    setStatusMessage("Fetching live Bengaluru RSS feeds & running AI extraction...");
    setError("");
    try {
      const res = await triggerPipeline(5);
      setStatusMessage(
        `Processed ${res.newly_processed} new (${res.merged_into_existing} merged, ${res.duplicates_skipped} duplicates skipped).`
      );
      await loadData();
    } catch (err) {
      setError("Pipeline run failed. Check that Ollama & backend are running.");
      setStatusMessage("");
    } finally {
      setIngesting(false);
    }
  }

  function handleEventReviewed(updatedEvent) {
    setEvents((prev) =>
      prev.map((ev) => (ev.id === updatedEvent.id ? updatedEvent : ev))
    );
    setSelectedEvent(updatedEvent);
    fetchMetrics().then(setMetrics).catch(() => {});
  }

  return (
    <div className="h-screen w-screen flex flex-col bg-slate-950 text-slate-100 overflow-hidden">
      {/* Top Navbar */}
      <header className="flex flex-wrap items-center justify-between gap-3 px-5 py-3 bg-slate-900 border-b border-slate-800 shrink-0">
        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-lg bg-blue-600/20 border border-blue-500/30 text-blue-400">
            <Radio className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight text-white leading-none">
              SignalDesk
            </h1>
            <p className="text-xs text-slate-400 mt-0.5">
              Bengaluru AI Event Intelligence Dashboard
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {statusMessage && (
            <span className="hidden md:inline text-xs text-slate-300 bg-slate-800 px-3 py-1.5 rounded-full border border-slate-700">
              {statusMessage}
            </span>
          )}
          <button
            onClick={handleIngest}
            disabled={ingesting}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:bg-slate-700 text-sm font-semibold text-white cursor-pointer transition"
          >
            <RefreshCw className={`w-4 h-4 ${ingesting ? "animate-spin" : ""}`} />
            {ingesting ? "Ingesting..." : "+ Ingest 5 Live Articles"}
          </button>
        </div>
      </header>

      {/* KPI Metrics Bar */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 px-5 py-3 bg-slate-950 border-b border-slate-800 shrink-0">
        <div className="flex items-center gap-3 bg-slate-900/80 border border-slate-800 rounded-lg px-3.5 py-2.5">
          <Activity className="w-5 h-5 text-blue-400 shrink-0" />
          <div>
            <div className="text-xs text-slate-400">Total Events</div>
            <div className="text-lg font-bold text-white">
              {metrics ? metrics.total_events : "--"}
              <span className="text-xs font-normal text-slate-400 ml-1.5">
                ({metrics ? metrics.total_articles : 0} articles)
              </span>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3 bg-slate-900/80 border border-slate-800 rounded-lg px-3.5 py-2.5">
          <AlertTriangle className="w-5 h-5 text-red-400 shrink-0" />
          <div>
            <div className="text-xs text-slate-400">High Severity</div>
            <div className="text-lg font-bold text-red-400">
              {metrics ? metrics.high_severity_events : "--"}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3 bg-slate-900/80 border border-slate-800 rounded-lg px-3.5 py-2.5">
          <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0" />
          <div>
            <div className="text-xs text-slate-400">Human Reviewed</div>
            <div className="text-lg font-bold text-emerald-400">
              {metrics ? `${metrics.reviewed_events} (${metrics.reviewed_pct}%)` : "--"}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3 bg-slate-900/80 border border-slate-800 rounded-lg px-3.5 py-2.5">
          <Clock className="w-5 h-5 text-amber-400 shrink-0" />
          <div>
            <div className="text-xs text-slate-400">Avg AI Time</div>
            <div className="text-lg font-bold text-white">
              {metrics ? `${metrics.avg_processing_time_sec}s` : "--"}
            </div>
          </div>
        </div>
      </div>

      {/* Main Split-Screen Workspace */}
      <div className="flex-1 flex flex-col md:flex-row overflow-hidden">
        {/* Left Sidebar: Search, Filters & Event Feed */}
        <aside className="w-full md:w-96 lg:w-[420px] flex flex-col bg-slate-900/60 border-r border-slate-800 shrink-0 h-1/2 md:h-full">
          {/* Search & Filter Controls */}
          <div className="p-3.5 border-b border-slate-800 space-y-2.5">
            <div className="relative">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search headline, summary, or locality..."
                className="w-full pl-9 pr-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-blue-500"
              />
            </div>

            <div className="grid grid-cols-2 gap-2">
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="rounded-lg bg-slate-950 border border-slate-700 px-2.5 py-1.5 text-xs text-slate-200"
              >
                {CATEGORIES.map((c) => (
                  <option key={c} value={c}>
                    Category: {c}
                  </option>
                ))}
              </select>

              <select
                value={severity}
                onChange={(e) => setSeverity(e.target.value)}
                className="rounded-lg bg-slate-950 border border-slate-700 px-2.5 py-1.5 text-xs text-slate-200"
              >
                {SEVERITIES.map((s) => (
                  <option key={s} value={s}>
                    Severity: {s}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Scrollable Event List */}
          <div className="flex-1 overflow-y-auto p-3 space-y-2.5">
            {error && (
              <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-xs text-red-300">
                {error}
              </div>
            )}

            {loading ? (
              <div className="text-center py-10 text-sm text-slate-400">
                Loading events...
              </div>
            ) : events.length === 0 ? (
              <div className="text-center py-10 text-sm text-slate-400">
                No matching events found. Try clearing filters or ingesting new articles.
              </div>
            ) : (
              events.map((ev) => {
                const isSelected = selectedEvent && selectedEvent.id === ev.id;
                return (
                  <button
                    key={ev.id}
                    onClick={() => setSelectedEvent(ev)}
                    className={`w-full text-left p-3.5 rounded-lg border transition cursor-pointer ${
                      isSelected
                        ? "bg-blue-600/15 border-blue-500/60"
                        : "bg-slate-900 hover:bg-slate-800/80 border-slate-800"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2 mb-1.5">
                      <div className="flex items-center gap-1.5">
                        <span className="px-2 py-0.5 text-[11px] font-semibold rounded bg-slate-800 text-slate-200">
                          {ev.category}
                        </span>
                        <span
                          className={`px-2 py-0.5 text-[11px] font-semibold rounded ${
                            ev.severity === "High"
                              ? "bg-red-500/20 text-red-300"
                              : ev.severity === "Medium"
                              ? "bg-orange-500/20 text-orange-300"
                              : "bg-emerald-500/20 text-emerald-300"
                          }`}
                        >
                          {ev.severity}
                        </span>
                      </div>
                      {ev.is_reviewed && (
                        <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                      )}
                    </div>

                    <h3 className="text-sm font-semibold text-white leading-snug line-clamp-2">
                      {ev.title}
                    </h3>
                    <p className="text-xs text-slate-400 mt-1 line-clamp-2">
                      {ev.summary}
                    </p>

                    <div className="mt-2 flex items-center justify-between text-[11px] text-slate-400">
                      <span className="inline-flex items-center gap-1">
                        <MapPin className="w-3 h-3 text-blue-400" />
                        {ev.location_name}
                      </span>
                      <span>
                        {ev.articles?.length || 1}{" "}
                        {(ev.articles?.length || 1) === 1 ? "source" : "sources"}
                      </span>
                    </div>
                  </button>
                );
              })
            )}
          </div>
        </aside>

        {/* Right Panel: Interactive Map */}
        <main className="flex-1 h-1/2 md:h-full relative">
          <EventMap
            events={events}
            selectedEvent={selectedEvent}
            onSelectEvent={setSelectedEvent}
          />
        </main>
      </div>

      {/* Slide-Over Detail & Review Drawer */}
      <EventDrawer
        event={selectedEvent}
        onClose={() => setSelectedEvent(null)}
        onReviewed={handleEventReviewed}
      />
    </div>
  );
}