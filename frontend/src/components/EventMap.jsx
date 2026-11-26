import { useEffect } from "react";
import { MapContainer, TileLayer, CircleMarker, Popup, useMap } from "react-leaflet";
import "leaflet/dist/leaflet.css";

const BENGALURU_CENTER = [12.9716, 77.5946];

const SEVERITY_COLORS = {
  High: "#ef4444",
  Medium: "#f97316",
  Low: "#22c55e",
};

function MapFlyTo({ selectedEvent }) {
  const map = useMap();
  useEffect(() => {
    if (selectedEvent) {
      map.flyTo([selectedEvent.lat, selectedEvent.lon], 13, { duration: 0.7 });
    }
  }, [selectedEvent, map]);
  return null;
}

function spreadOverlappingEvents(events) {
  const coordGroups = {};
  events.forEach((ev) => {
    const key = `${ev.lat.toFixed(4)},${ev.lon.toFixed(4)}`;
    if (!coordGroups[key]) coordGroups[key] = [];
    coordGroups[key].push(ev);
  });

  const positioned = [];
  Object.values(coordGroups).forEach((group) => {
    if (group.length === 1) {
      positioned.push({ ...group[0], displayLat: group[0].lat, displayLon: group[0].lon });
    } else {
      const radius = 0.008;
      group.forEach((ev, idx) => {
        const angle = (2 * Math.PI * idx) / group.length;
        positioned.push({
          ...ev,
          displayLat: ev.lat + radius * Math.cos(angle),
          displayLon: ev.lon + radius * Math.sin(angle),
        });
      });
    }
  });
  return positioned;
}

export default function EventMap({ events, selectedEvent, onSelectEvent }) {
  const plottedEvents = spreadOverlappingEvents(events);

  return (
    <div className="relative h-full w-full">
      <MapContainer center={BENGALURU_CENTER} zoom={11} className="h-full w-full z-0">
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <MapFlyTo selectedEvent={selectedEvent} />

        {plottedEvents.map((ev) => {
          const color = SEVERITY_COLORS[ev.severity] || "#3b82f6";
          const isApprox = (ev.geo_accuracy || "").toLowerCase().startsWith("low");
          const isSelected = selectedEvent && selectedEvent.id === ev.id;

          return (
            <CircleMarker
              key={ev.id}
              center={[ev.displayLat, ev.displayLon]}
              radius={isSelected ? 12 : 9}
              pathOptions={{
                color: isSelected ? "#ffffff" : color,
                fillColor: color,
                fillOpacity: isApprox ? 0.45 : 0.85,
                weight: isSelected ? 3 : 2,
                dashArray: isApprox ? "4 4" : undefined,
              }}
              eventHandlers={{
                click: () => onSelectEvent(ev),
              }}
            >
              <Popup>
                <div className="text-slate-900 max-w-xs space-y-1">
                  <div className="flex items-center gap-2 text-xs font-semibold">
                    <span className="px-1.5 py-0.5 rounded bg-slate-200">{ev.category}</span>
                    <span style={{ color }}>{ev.severity}</span>
                    {ev.is_reviewed && (
                      <span className="text-emerald-700 font-bold">Verified</span>
                    )}
                  </div>
                  <p className="font-bold text-sm leading-snug">{ev.title}</p>
                  <p className="text-xs text-slate-600">{ev.location_name}</p>
                  <button
                    onClick={() => onSelectEvent(ev)}
                    className="mt-1 text-xs font-semibold text-blue-600 hover:underline cursor-pointer"
                  >
                    Open details &amp; review -&gt;
                  </button>
                </div>
              </Popup>
            </CircleMarker>
          );
        })}
      </MapContainer>

      {/* Map Legend */}
      <div className="absolute bottom-4 right-4 z-[400] bg-slate-900/90 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-300 space-y-1 backdrop-blur">
        <div className="flex items-center gap-3">
          <span className="flex items-center gap-1">
            <span className="w-2.5 h-2.5 rounded-full bg-red-500 inline-block" /> High
          </span>
          <span className="flex items-center gap-1">
            <span className="w-2.5 h-2.5 rounded-full bg-orange-500 inline-block" /> Medium
          </span>
          <span className="flex items-center gap-1">
            <span className="w-2.5 h-2.5 rounded-full bg-green-500 inline-block" /> Low
          </span>
        </div>
        <div className="text-[11px] text-slate-400">
          Dashed ring = approximate city-level pin
        </div>
      </div>
    </div>
  );
}