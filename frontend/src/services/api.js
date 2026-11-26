const API_BASE = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

export async function fetchEvents({ category = "All", severity = "All", search = "" } = {}) {
  const params = new URLSearchParams();
  if (category && category !== "All") params.append("category", category);
  if (severity && severity !== "All") params.append("severity", severity);
  if (search.trim()) params.append("search", search.trim());

  const query = params.toString() ? `?${params.toString()}` : "";
  const res = await fetch(`${API_BASE}/api/v1/events${query}`);
  if (!res.ok) throw new Error("Failed to load events");
  return res.json();
}

export async function fetchMetrics() {
  const res = await fetch(`${API_BASE}/api/v1/metrics`);
  if (!res.ok) throw new Error("Failed to load metrics");
  return res.json();
}

export async function triggerPipeline(maxNew = 5) {
  const res = await fetch(`${API_BASE}/api/v1/pipeline/run?max_new=${maxNew}`, {
    method: "POST",
  });
  if (!res.ok) throw new Error("Pipeline run failed");
  return res.json();
}

export async function submitEventReview(eventId, payload) {
  const res = await fetch(`${API_BASE}/api/v1/events/${eventId}/review`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error("Failed to submit review");
  return res.json();
}