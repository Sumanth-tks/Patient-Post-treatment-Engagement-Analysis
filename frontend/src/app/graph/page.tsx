"use client";

import { useEffect, useState, useRef, useCallback } from "react";
import dynamic from "next/dynamic";
import {
  RefreshCw, Users, Stethoscope, Heart,
  AlertCircle, TrendingUp, Minus, TrendingDown,
  X, ZoomIn, ZoomOut, Maximize2,
} from "lucide-react";

// ── Dynamic import — disables SSR for canvas-based graph ─────
const ForceGraph2D = dynamic(() => import("react-force-graph-2d"), {
  ssr: false,
  loading: () => (
    <div className="flex items-center justify-center w-full h-full bg-slate-900 text-slate-400 text-sm">
      <div className="text-center space-y-2">
        <div className="w-8 h-8 border-2 border-slate-600 border-t-blue-500 rounded-full animate-spin mx-auto" />
        <div>Loading graph engine…</div>
      </div>
    </div>
  ),
});

// ── Types ──────────────────────────────────────────────────────
interface GraphNode {
  id: string;
  nodeType: "patient" | "doctor" | "family_card" | "complaint";
  label: string;
  color: string;
  size: number;
  risk?: string;
  attended?: number;
  noshows?: number;
  upcoming?: number;
  language?: string;
  age?: number;
  gender?: string;
  department?: string;
  specialty?: string;
  patient_count?: number;
  members?: number;
  snippet?: string;
  urgent?: boolean;
  // D3 internal (added by force sim)
  x?: number;
  y?: number;
}

interface GraphLink {
  source: string | GraphNode;
  target: string | GraphNode;
  type: string;
  color: string;
  value: number;
  attended?: number;
  noshows?: number;
}

interface GraphData {
  nodes: GraphNode[];
  links: GraphLink[];
  stats: {
    total_nodes: number;
    total_links: number;
    patients: number;
    doctors: number;
    family_cards: number;
    open_complaints: number;
  };
}

// ── Constants ─────────────────────────────────────────────────
const RISK_LABEL: Record<string, string> = {
  high: "High Risk", medium: "Medium Risk", low: "Low Risk",
};
const RISK_COLOR: Record<string, string> = {
  high: "#ef4444", medium: "#f59e0b", low: "#22c55e",
};
const LANG_LABEL: Record<string, string> = {
  en: "English", hi: "Hindi", te: "Telugu",
};

// ── Node detail panel ─────────────────────────────────────────
function NodePanel({ node, onClose }: { node: GraphNode; onClose: () => void }) {
  const total = (node.attended ?? 0) + (node.noshows ?? 0);
  const rate  = total > 0 ? Math.round(((node.noshows ?? 0) / total) * 100) : 0;

  return (
    <div className="absolute top-4 right-4 w-72 bg-white rounded-2xl shadow-2xl border border-slate-200 overflow-hidden z-20">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-slate-100"
        style={{ background: node.color + "18" }}>
        <div className="flex items-center gap-2.5">
          <div className="w-3 h-3 rounded-full" style={{ background: node.color }} />
          <span className="font-bold text-slate-800 text-sm truncate">{node.label}</span>
        </div>
        <button onClick={onClose}
          className="text-slate-400 hover:text-slate-600 p-1 rounded-lg hover:bg-slate-100">
          <X size={14} />
        </button>
      </div>

      {/* Content */}
      <div className="p-4 space-y-3 text-sm">
        {node.nodeType === "patient" && (
          <>
            <Row label="Type" value={
              <span className="badge" style={{ background: RISK_COLOR[node.risk || "low"] + "20", color: RISK_COLOR[node.risk || "low"] }}>
                {node.risk === "high"   && <TrendingUp  size={10} className="inline mr-0.5" />}
                {node.risk === "medium" && <Minus       size={10} className="inline mr-0.5" />}
                {node.risk === "low"    && <TrendingDown size={10} className="inline mr-0.5" />}
                {RISK_LABEL[node.risk || "low"]}
              </span>
            } />
            {node.age     && <Row label="Age / Gender"  value={`${node.age}y · ${node.gender || "—"}`} />}
            {node.language && <Row label="Language"     value={LANG_LABEL[node.language] || node.language} />}
            <div className="grid grid-cols-3 gap-2 pt-1">
              {[
                { v: node.attended, l: "Attended",  c: "#22c55e" },
                { v: node.noshows,  l: "No-Shows",  c: "#ef4444" },
                { v: node.upcoming, l: "Upcoming",  c: "#3b82f6" },
              ].map(({ v, l, c }) => (
                <div key={l} className="text-center rounded-lg py-2 bg-slate-50">
                  <div className="text-xl font-bold" style={{ color: c }}>{v ?? 0}</div>
                  <div className="text-[10px] text-slate-500 mt-0.5">{l}</div>
                </div>
              ))}
            </div>
            {total > 0 && (
              <div>
                <div className="flex justify-between text-xs mb-1">
                  <span className="text-slate-500">No-show rate</span>
                  <span className="font-semibold" style={{ color: RISK_COLOR[node.risk || "low"] }}>
                    {rate}%
                  </span>
                </div>
                <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
                  <div className="h-full rounded-full transition-all"
                    style={{ width: `${rate}%`, background: RISK_COLOR[node.risk || "low"] }} />
                </div>
              </div>
            )}
          </>
        )}

        {node.nodeType === "doctor" && (
          <>
            <Row label="Department" value={node.department || "—"} />
            <Row label="Specialty"  value={node.specialty  || "—"} />
            <div className="grid grid-cols-2 gap-2 pt-1">
              <div className="text-center rounded-lg py-2 bg-slate-50">
                <div className="text-xl font-bold text-blue-600">{node.patient_count ?? 0}</div>
                <div className="text-[10px] text-slate-500 mt-0.5">Patients</div>
              </div>
              <div className="text-center rounded-lg py-2 bg-slate-50">
                <div className="text-xl font-bold text-slate-700">{node.total_appts ?? 0}</div>
                <div className="text-[10px] text-slate-500 mt-0.5">Appointments</div>
              </div>
            </div>
          </>
        )}

        {node.nodeType === "family_card" && (
          <Row label="Family Members" value={String(node.members ?? 0)} />
        )}

        {node.nodeType === "complaint" && (
          <>
            {node.urgent && (
              <div className="flex items-center gap-1.5 text-xs text-red-600 font-semibold bg-red-50 rounded-lg px-3 py-1.5">
                <AlertCircle size={12} /> Urgent complaint
              </div>
            )}
            {node.snippet && <p className="text-xs text-slate-600 italic">"{node.snippet}…"</p>}
          </>
        )}
      </div>
    </div>
  );
}

function Row({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between">
      <span className="text-xs text-slate-500">{label}</span>
      <span className="text-xs font-semibold text-slate-800">{value}</span>
    </div>
  );
}

// ── Legend ────────────────────────────────────────────────────
function Legend() {
  const items = [
    { color: "#ef4444", label: "High-risk patient",   shape: "circle" },
    { color: "#f59e0b", label: "Medium-risk patient", shape: "circle" },
    { color: "#22c55e", label: "Low-risk patient",    shape: "circle" },
    { color: "#3b82f6", label: "Doctor",              shape: "diamond" },
    { color: "#8b5cf6", label: "Family card",         shape: "square" },
    { color: "#f97316", label: "Open complaint",      shape: "triangle" },
  ];
  const edges = [
    { color: "#22c55e", label: "Good attendance" },
    { color: "#f59e0b", label: "Some no-shows" },
    { color: "#ef4444", label: "Frequent no-shows" },
    { color: "#8b5cf6", label: "Family link" },
  ];

  return (
    <div className="absolute bottom-4 left-4 bg-white/95 backdrop-blur-sm rounded-2xl shadow-lg border border-slate-200 p-3 z-10 min-w-44">
      <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-2">Legend</p>
      <div className="space-y-1.5">
        {items.map((i) => (
          <div key={i.label} className="flex items-center gap-2">
            <div className="w-3 h-3 rounded-full shrink-0" style={{ background: i.color }} />
            <span className="text-[11px] text-slate-600">{i.label}</span>
          </div>
        ))}
      </div>
      <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mt-3 mb-2">Edges</p>
      <div className="space-y-1.5">
        {edges.map((e) => (
          <div key={e.label} className="flex items-center gap-2">
            <div className="w-4 h-0.5 rounded-full shrink-0" style={{ background: e.color }} />
            <span className="text-[11px] text-slate-600">{e.label}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

// ── Main page ─────────────────────────────────────────────────
export default function GraphPage() {
  const [graphData, setGraphData] = useState<GraphData | null>(null);
  const [selected,  setSelected]  = useState<GraphNode | null>(null);
  const [loading,   setLoading]   = useState(true);
  const [filters,   setFilters]   = useState({
    showPatients:   true,
    showDoctors:    true,
    showFamilies:   true,
    showComplaints: true,
    riskFilter:     "all",
  });
  const graphRef = useRef<any>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const [dims, setDims] = useState({ w: 900, h: 600 });

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await fetch("/api/analytics/graph-data");
      const data: GraphData = await res.json();
      setGraphData(data);
    } catch {
      /* ignore */
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  // Measure container
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const ro = new ResizeObserver((entries) => {
      const { width, height } = entries[0].contentRect;
      setDims({ w: Math.floor(width), h: Math.floor(height) });
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  // Filtered data
  const filteredData = graphData
    ? {
        nodes: graphData.nodes.filter((n) => {
          if (n.nodeType === "patient") {
            if (!filters.showPatients) return false;
            if (filters.riskFilter !== "all" && n.risk !== filters.riskFilter) return false;
          }
          if (n.nodeType === "doctor"     && !filters.showDoctors)    return false;
          if (n.nodeType === "family_card"&& !filters.showFamilies)   return false;
          if (n.nodeType === "complaint"  && !filters.showComplaints) return false;
          return true;
        }),
        links: graphData.links,
      }
    : { nodes: [], links: [] };

  // Custom node rendering
  const paintNode = useCallback(
    (node: GraphNode, ctx: CanvasRenderingContext2D, scale: number) => {
      const r     = (node.size || 5);
      const x     = node.x || 0;
      const y     = node.y || 0;
      const color = node.color || "#94a3b8";
      const isSelected = selected?.id === node.id;

      // Glow on selection
      if (isSelected) {
        ctx.shadowBlur  = 12;
        ctx.shadowColor = color;
      }

      ctx.beginPath();
      if (node.nodeType === "doctor") {
        // Diamond
        ctx.moveTo(x,     y - r * 1.3);
        ctx.lineTo(x + r, y);
        ctx.lineTo(x,     y + r * 1.3);
        ctx.lineTo(x - r, y);
        ctx.closePath();
      } else if (node.nodeType === "family_card") {
        // Rounded square
        const s = r * 1.1;
        ctx.roundRect(x - s, y - s, s * 2, s * 2, 3);
      } else if (node.nodeType === "complaint") {
        // Triangle
        ctx.moveTo(x,         y - r * 1.2);
        ctx.lineTo(x + r,     y + r * 0.8);
        ctx.lineTo(x - r,     y + r * 0.8);
        ctx.closePath();
      } else {
        // Circle (patient)
        ctx.arc(x, y, r, 0, Math.PI * 2);
      }

      ctx.fillStyle = color;
      ctx.fill();

      if (isSelected) {
        ctx.strokeStyle = "white";
        ctx.lineWidth   = 2;
        ctx.stroke();
        ctx.shadowBlur  = 0;
      }

      // Always show first name — scale font with zoom
      const fs = Math.max(11 / Math.max(scale, 0.5), 3);
      ctx.font         = `700 ${fs}px -apple-system, sans-serif`;
      ctx.textAlign    = "center";
      ctx.textBaseline = "top";
      const shortLabel = node.label.split(" ")[0];
      // Dark outline for contrast
      ctx.strokeStyle  = "#0f172a";
      ctx.lineWidth    = 3;
      ctx.strokeText(shortLabel, x, y + r + 2);
      // White fill on top
      ctx.fillStyle    = "#ffffff";
      ctx.fillText(shortLabel, x, y + r + 2);
    },
    [selected],
  );

  const handleNodeClick = useCallback((node: GraphNode) => {
    setSelected((prev) => (prev?.id === node.id ? null : node));
  }, []);

  const handleZoomIn  = () => graphRef.current?.zoom(graphRef.current.zoom() * 1.4, 400);
  const handleZoomOut = () => graphRef.current?.zoom(graphRef.current.zoom() / 1.4, 400);
  const handleFit     = () => graphRef.current?.zoomToFit(400, 48);

  const stats = graphData?.stats;

  return (
    <div className="flex flex-col h-screen overflow-hidden bg-slate-950">
      {/* Top bar */}
      <div className="flex items-center justify-between px-5 py-3 bg-slate-900 border-b border-slate-800 shrink-0">
        <div className="flex items-center gap-4">
          <div>
            <h1 className="text-white font-bold text-sm">Patient Network Graph</h1>
            <p className="text-slate-400 text-xs mt-0.5">
              Force-directed visualisation of patient-doctor relationships
            </p>
          </div>
          {stats && (
            <div className="flex items-center gap-3 ml-4">
              {[
                { icon: Users,         val: stats.patients,        label: "Patients",   color: "text-blue-400" },
                { icon: Stethoscope,   val: stats.doctors,         label: "Doctors",    color: "text-teal-400" },
                { icon: Heart,         val: stats.family_cards,    label: "Families",   color: "text-purple-400" },
                { icon: AlertCircle,   val: stats.open_complaints, label: "Complaints", color: "text-orange-400" },
              ].map(({ icon: Icon, val, label, color }) => (
                <div key={label}
                  className="flex items-center gap-1.5 bg-slate-800 rounded-lg px-2.5 py-1.5">
                  <Icon size={12} className={color} />
                  <span className="text-white text-xs font-bold">{val}</span>
                  <span className="text-slate-500 text-[10px]">{label}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="flex items-center gap-2">
          {/* Filter pills */}
          {[
            { key: "showPatients",   label: "Patients",   color: "bg-blue-600"   },
            { key: "showDoctors",    label: "Doctors",    color: "bg-teal-600"   },
            { key: "showFamilies",   label: "Families",   color: "bg-purple-600" },
            { key: "showComplaints", label: "Complaints", color: "bg-orange-600" },
          ].map(({ key, label, color }) => (
            <button
              key={key}
              onClick={() => setFilters((f) => ({ ...f, [key]: !f[key as keyof typeof f] }))}
              className={`px-2.5 py-1 rounded-full text-xs font-semibold transition-all ${
                filters[key as keyof typeof filters]
                  ? `${color} text-white`
                  : "bg-slate-700 text-slate-400"
              }`}
            >
              {label}
            </button>
          ))}

          <select
            value={filters.riskFilter}
            onChange={(e) => setFilters((f) => ({ ...f, riskFilter: e.target.value }))}
            className="bg-slate-700 text-slate-200 text-xs rounded-lg px-2.5 py-1 border-0 outline-none"
          >
            <option value="all">All Risk</option>
            <option value="high">High Risk</option>
            <option value="medium">Medium Risk</option>
            <option value="low">Low Risk</option>
          </select>

          <button onClick={load}
            className="flex items-center gap-1.5 bg-slate-700 hover:bg-slate-600 text-slate-200 text-xs font-medium px-3 py-1.5 rounded-lg transition-colors">
            <RefreshCw size={12} className={loading ? "animate-spin" : ""} />
            Refresh
          </button>
        </div>
      </div>

      {/* Graph area */}
      <div className="flex-1 relative overflow-hidden" ref={containerRef}>
        {loading ? (
          <div className="flex items-center justify-center w-full h-full bg-slate-950 text-slate-500 text-sm">
            <div className="text-center space-y-3">
              <div className="w-10 h-10 border-2 border-slate-700 border-t-blue-500 rounded-full animate-spin mx-auto" />
              <div>Loading graph data…</div>
            </div>
          </div>
        ) : filteredData.nodes.length === 0 ? (
          <div className="flex items-center justify-center w-full h-full text-slate-500 text-sm">
            No data. Submit some discharges first.
          </div>
        ) : (
          <ForceGraph2D
            ref={graphRef}
            graphData={filteredData as any}
            width={dims.w}
            height={dims.h}
            backgroundColor="#0f172a"
            nodeCanvasObject={paintNode as any}
            nodeCanvasObjectMode={() => "replace"}
            nodeLabel={(n: any) => `${n.label}${n.risk ? ` (${n.risk} risk)` : ""}`}
            linkColor={(l: any) => l.color || "#334155"}
            linkWidth={(l: any) => Math.max((l.value || 1) * 0.8, 0.6)}
            linkDirectionalArrowLength={3.5}
            linkDirectionalArrowRelPos={0.88}
            linkDirectionalParticles={(l: any) => l.type === "appointment" ? 2 : 0}
            linkDirectionalParticleColor={(l: any) => l.color || "#94a3b8"}
            linkDirectionalParticleWidth={1.5}
            linkDirectionalParticleSpeed={0.004}
            onNodeClick={handleNodeClick as any}
            onBackgroundClick={() => setSelected(null)}
            enableNodeDrag
            enableZoomInteraction
            cooldownTicks={120}
            d3AlphaDecay={0.015}
            d3VelocityDecay={0.3}
          />
        )}

        {/* Legend */}
        <Legend />

        {/* Zoom controls */}
        <div className="absolute bottom-4 right-4 flex flex-col gap-1.5 z-10">
          {[
            { Icon: ZoomIn,    action: handleZoomIn,  title: "Zoom in"  },
            { Icon: ZoomOut,   action: handleZoomOut, title: "Zoom out" },
            { Icon: Maximize2, action: handleFit,     title: "Fit view" },
          ].map(({ Icon, action, title }) => (
            <button
              key={title}
              title={title}
              onClick={action}
              className="w-8 h-8 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg flex items-center justify-center transition-colors border border-slate-700"
            >
              <Icon size={13} />
            </button>
          ))}
        </div>

        {/* Node detail panel */}
        {selected && (
          <NodePanel node={selected} onClose={() => setSelected(null)} />
        )}

        {/* Summary bar at bottom */}
        {graphData && (
          <div className="absolute top-3 left-1/2 -translate-x-1/2 flex items-center gap-3 bg-slate-900/90 backdrop-blur-sm border border-slate-700 rounded-full px-4 py-1.5 z-10">
            <span className="text-slate-400 text-xs">
              {filteredData.nodes.length} nodes · {filteredData.links.length} edges
            </span>
            {filters.riskFilter !== "all" && (
              <span className="text-xs font-semibold px-2 py-0.5 rounded-full"
                style={{
                  background: RISK_COLOR[filters.riskFilter] + "25",
                  color: RISK_COLOR[filters.riskFilter],
                }}>
                {RISK_LABEL[filters.riskFilter]} only
              </span>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
