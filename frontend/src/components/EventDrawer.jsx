import { useEffect, useState } from "react";
import { X, ExternalLink, CheckCircle2, MapPin, FileText, Save } from "lucide-react";
import { submitEventReview } from "../services/api";

const CATEGORIES = [
  "Flood",
  "Traffic",
  "Power Outage",
  "Water Supply",
  "Crime / Security",
  "Infrastructure",
  "Weather",
  "Other",
];

const SEVERITIES = ["Low", "Medium", "High"];

export default function EventDrawer({ event, onClose, onReviewed }) {
  const [category, setCategory] = useState("");
  const [severity, setSeverity] = useState("");
  const [locationName, setLocationName] = useState("");
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (event) {
      setCategory(event.category);
      setSeverity(event.severity);
      setLocationName(event.location_name);
      setNotes("");
      setError("");
    }
  }, [event]);

  if (!event) return null;

  const isApprox = (event.geo_accuracy || "").toLowerCase().startsWith("low");

  async function handleSaveReview(e) {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      const updated = await submitEventReview(event.id, {
        category,
        severity,
        location_name: locationName,
        notes: notes.trim() || null,
      });
      onReviewed(updated);
    } catch (err) {
      setError(err.message || "Could not save review");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="fixed inset-y-0 right-0 z-[500] w-full max-w-md bg-slate-900 border-l border-slate-800 shadow-2xl flex flex-col">
      {/* Header */}
      <div className="flex items-start justify-between gap-3 p-4 border-b border-slate-800">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="px-2 py-0.5 text-xs font-semibold rounded bg-blue-500/20 text-blue-300 border border-blue-500/30">
              {event.category}
            </span>
            <span
              className={`px-2 py-0.5 text-xs font-semibold rounded ${
                event.severity === "High"
                  ? "bg-red-500/20 text-red-300 border border-red-500/30"
                  : event.severity === "Medium"
                  ? "bg-orange-500/20 text-orange-300 border border-orange-500/30"
                  : "bg-emerald-500/20 text-emerald-300 border border-emerald-500/30"
              }`}
            >
              {event.severity} Severity
            </span>
            {event.is_reviewed && (
              <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-400">
                <CheckCircle2 className="w-3.5 h-3.5" /> Reviewed
              </span>
            )}
          </div>
          <h2 className="text-base font-semibold text-white leading-snug">{event.title}</h2>
        </div>
        <button
          onClick={onClose}
          className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 cursor-pointer"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Scrollable Body */}
      <div className="flex-1 overflow-y-auto p-4 space-y-5">
        {/* AI Summary */}
        <div className="bg-slate-950/70 border border-slate-800 rounded-lg p-3.5 space-y-2">
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            AI Summary
          </div>
          <p className="text-sm text-slate-200 leading-relaxed">
            {event.summary || "No summary available."}
          </p>
          <div className="flex flex-wrap items-center gap-2 pt-1 text-xs text-slate-400">
            <span className="inline-flex items-center gap-1">
              <MapPin className="w-3.5 h-3.5 text-blue-400" />
              {event.location_name}
            </span>
            <span
              className={`px-1.5 py-0.5 rounded text-[11px] ${
                isApprox
                  ? "bg-amber-500/15 text-amber-300 border border-amber-500/30"
                  : "bg-slate-800 text-slate-300"
              }`}
            >
              {event.geo_accuracy}
            </span>
            {event.entities && (
              <span className="text-slate-400">Entities: {event.entities}</span>
            )}
          </div>
        </div>

        {/* Supporting Source Articles */}
        <div className="space-y-2">
          <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
            <FileText className="w-3.5 h-3.5" />
            Supporting Sources ({event.articles?.length || 0})
          </div>
          <div className="space-y-2">
            {(event.articles || []).map((art) => (
              <a
                key={art.id}
                href={art.url}
                target="_blank"
                rel="noreferrer"
                className="block p-3 rounded-lg bg-slate-800/60 hover:bg-slate-800 border border-slate-700/60 transition"
              >
                <div className="flex items-start justify-between gap-2">
                  <span className="text-sm font-medium text-slate-100 leading-snug">
                    {art.title}
                  </span>
                  <ExternalLink className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
                </div>
                <div className="mt-1 text-xs text-slate-400">
                  {art.source} {art.published_at ? `| ${art.published_at}` : ""}
                </div>
              </a>
            ))}
          </div>
        </div>

        {/* Human Review Form */}
        <form
          onSubmit={handleSaveReview}
          className="bg-slate-950/70 border border-slate-800 rounded-lg p-3.5 space-y-3"
        >
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Human Review &amp; Verification
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Category</label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full rounded-md bg-slate-900 border border-slate-700 px-2.5 py-1.5 text-sm text-white"
              >
                {CATEGORIES.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Severity</label>
              <select
                value={severity}
                onChange={(e) => setSeverity(e.target.value)}
                className="w-full rounded-md bg-slate-900 border border-slate-700 px-2.5 py-1.5 text-sm text-white"
              >
                {SEVERITIES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1">Location</label>
            <input
              type="text"
              value={locationName}
              onChange={(e) => setLocationName(e.target.value)}
              className="w-full rounded-md bg-slate-900 border border-slate-700 px-2.5 py-1.5 text-sm text-white"
            />
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1">Review Notes (optional)</label>
            <textarea
              rows={2}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="e.g., Corrected locality or confirmed category..."
              className="w-full rounded-md bg-slate-900 border border-slate-700 px-2.5 py-1.5 text-sm text-white"
            />
          </div>

          {error && <p className="text-xs text-red-400">{error}</p>}

          <button
            type="submit"
            disabled={saving}
            className="w-full inline-flex items-center justify-center gap-2 rounded-md bg-emerald-600 hover:bg-emerald-500 disabled:bg-slate-700 px-3 py-2 text-sm font-semibold text-white cursor-pointer transition"
          >
            <Save className="w-4 h-4" />
            {saving ? "Saving..." : "Save & Mark as Reviewed"}
          </button>
        </form>
      </div>
    </div>
  );
}