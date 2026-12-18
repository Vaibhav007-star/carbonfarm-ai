import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import { Layers, MapPin } from "lucide-react";

export default function FarmMap({ farms, selectedFarmId, onSelectFarm }) {
  const mapContainerRef = useRef(null);
  const mapRef = useRef(null);
  const geoLayerRef = useRef(null);
  const tileLayersRef = useRef({});
  const [baseLayer, setBaseLayer] = useState("satellite");

  useEffect(() => {
    if (!mapContainerRef.current || mapRef.current) return;

    const map = L.map(mapContainerRef.current, {
      center: [22.5, 79.0],
      zoom: 5,
      zoomControl: true,
    });

    const satellite = L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
      { attribution: "Esri World Imagery" }
    );
    const street = L.tileLayer(
      "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
      { attribution: "OpenStreetMap" }
    );

    satellite.addTo(map);
    tileLayersRef.current = { satellite, street };
    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    const { satellite, street } = tileLayersRef.current;
    if (!map || !satellite || !street) return;

    if (baseLayer === "satellite") {
      if (map.hasLayer(street)) map.removeLayer(street);
      if (!map.hasLayer(satellite)) satellite.addTo(map);
    } else {
      if (map.hasLayer(satellite)) map.removeLayer(satellite);
      if (!map.hasLayer(street)) street.addTo(map);
    }
  }, [baseLayer]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !farms?.features?.length) return;

    if (geoLayerRef.current) {
      map.removeLayer(geoLayerRef.current);
    }

    const layer = L.geoJSON(farms, {
      style: (feature) => {
        const isSelected = feature.properties.farm_id === selectedFarmId;
        const isBurn = feature.properties.simulated_burn_risk;
        return {
          color: isSelected ? "#34d399" : isBurn ? "#f87171" : "#38bdf8",
          weight: isSelected ? 3.5 : 2,
          fillColor: isBurn ? "#ef4444" : "#10b981",
          fillOpacity: isSelected ? 0.45 : 0.25,
        };
      },
      onEachFeature: (feature, featureLayer) => {
        const p = feature.properties;
        featureLayer.bindTooltip(
          `<div class="text-xs font-semibold">${p.name}</div>
           <div class="text-[11px] opacity-80">${p.district}, ${p.state} • ${p.area_ha} ha</div>`,
          { sticky: true }
        );
        featureLayer.on("click", () => {
          onSelectFarm(p.farm_id);
        });
      },
    }).addTo(map);

    geoLayerRef.current = layer;

    // Also add clickable circle markers so small polygons are easy to spot at India zoom
    const selectedFeature = farms.features.find(
      (f) => f.properties.farm_id === selectedFarmId
    );
    if (selectedFeature) {
      const coords = selectedFeature.geometry.coordinates[0][0];
      map.flyTo([coords[1], coords[0]], 15, { duration: 0.9 });
    }
  }, [farms, selectedFarmId, onSelectFarm]);

  const handleResetIndiaView = () => {
    mapRef.current?.flyTo([22.5, 79.0], 5, { duration: 0.8 });
  };

  return (
    <div className="relative rounded-2xl border border-slate-800 bg-slate-900/80 overflow-hidden shadow-xl">
      <div className="flex items-center justify-between px-4 py-3 border-b border-slate-800/80 bg-slate-900/95">
        <div className="flex items-center gap-2">
          <MapPin className="w-4 h-4 text-emerald-400" />
          <h2 className="text-sm font-semibold text-slate-100">
            Indian Smallholder Parcel Map
          </h2>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleResetIndiaView}
            className="px-2.5 py-1 text-xs font-medium rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 transition"
          >
            All India
          </button>
          <button
            type="button"
            onClick={() =>
              setBaseLayer((prev) => (prev === "satellite" ? "street" : "satellite"))
            }
            className="flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium rounded-lg bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 hover:bg-emerald-500/25 transition"
          >
            <Layers className="w-3.5 h-3.5" />
            {baseLayer === "satellite" ? "Satellite" : "Street"}
          </button>
        </div>
      </div>

      <div ref={mapContainerRef} className="h-[340px] w-full z-0" />
    </div>
  );
}
