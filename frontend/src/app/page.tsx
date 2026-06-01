"use client";

import { useEffect, useState, useCallback } from "react";
import {
  Users, FileText, AlertCircle, CalendarCheck,
  MessageSquare, TrendingDown, RefreshCw, Wifi,
} from "lucide-react";
import { formatDistanceToNow } from "date-fns";
import {
  getDashboardStats, getRecentMessages, getComplaints,
  getRecentDischarges, createEventSource,
} from "@/lib/api";
import type { DashboardStats, WaMessage, Complaint, Discharge, LiveEvent } from "@/types";

// ── Stat card ──────────────────────────────────────────────────
function StatCard({
  label, value, icon: Icon, color, sub,
}: {
  label: string; value: number | string; icon: React.ElementType;
  color: string; sub?: string;
}) {
  return (
    <div className="card flex items-start gap-4">
      <div className={`p-2.5 rounded-lg ${color}`}>
        <Icon size={20} className="text-white" />
      </div>
      <div>
        <div className="text-2xl font-bold text-slate-800">{value}</div>
        <div className="text-xs font-medium text-slate-500 mt-0.5">{label}</div>
        {sub && <div className="text-xs text-slate-400 mt-0.5">{sub}</div>}
      </div>
    </div>
  );
}

// ── Pipeline status badge ─────────────────────────────────────
const STATUS_STYLE: Record<string, string> = {
  queued:          "badge badge-gray",
  simplifying:     "badge badge-blue",
  generating_pdfs: "badge badge-blue",
  sending:         "badge badge-yellow",
  completed:       "badge badge-green",
  error:           "badge badge-red",
};

export default function DashboardPage() {
  const [stats, setStats]         = useState<DashboardStats | null>(null);
  const [messages, setMessages]   = useState<WaMessage[]>([]);
  const [complaints, setComplaints] = useState<Complaint[]>([]);
  const [discharges, setDischarges] = useState<Discharge[]>([]);
  const [liveEvents, setLiveEvents] = useState<LiveEvent[]>([]);
  const [connected, setConnected]   = useState(false);
  const [loading, setLoading]       = useState(true);

  const load = useCallback(async () => {
    try {
      const [s, m, c, d] = await Promise.all([
        getDashboardStats(),
        getRecentMessages(20),
        getComplaints("open"),
        getRecentDischarges(8),
      ]);
      setStats(s as DashboardStats);
      setMessages(m as WaMessage[]);
      setComplaints(c as Complaint[]);
      setDischarges(d as Discharge[]);
    } catch {
      // API may not be ready on first load
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();

    const es = createEventSource();
    es.onopen = () => setConnected(true);
    es.onerror = () => setConnected(false);
    es.onmessage = (e) => {
      try {
        const event: LiveEvent = JSON.parse(e.data);
        setLiveEvents((prev) => [event, ...prev].slice(0, 30));
        // Refresh stats on meaningful events
        if (["discharge_sent", "complaint", "no_show_detected"].includes(event.type)) {
          load();
        }
      } catch {}
    };

    return () => es.close();
  }, [load]);

  const eventColor = (type: string) => {
    if (type === "urgency_alert") return "bg-red-500";
    if (type === "complaint") return "bg-amber-500";
    if (type === "discharge_sent") return "bg-emerald-500";
    if (type === "no_show_detected") return "bg-orange-500";
    return "bg-brand-400";
  };

  const eventLabel = (type: string) => type.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full min-h-screen">
        <div className="text-slate-400 text-sm">Loading dashboard…</div>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-800">Dashboard</h1>
          <p className="text-sm text-slate-500 mt-0.5">Live patient engagement overview</p>
        </div>
        <div className="flex items-center gap-3">
          <div className={`flex items-center gap-1.5 text-xs font-medium px-3 py-1.5 rounded-full ${
            connected ? "bg-emerald-100 text-emerald-700" : "bg-slate-100 text-slate-500"
          }`}>
            <Wifi size={12} />
            {connected ? "Live" : "Offline"}
          </div>
          <button onClick={load} className="btn-secondary flex items-center gap-2 py-1.5">
            <RefreshCw size={14} /> Refresh
          </button>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
        <StatCard label="Total Patients"       value={stats?.total_patients ?? 0}        icon={Users}         color="bg-brand-600" />
        <StatCard label="Discharges Today"     value={stats?.discharges_today ?? 0}      icon={FileText}      color="bg-emerald-600" />
        <StatCard label="Open Complaints"      value={stats?.open_complaints ?? 0}       icon={AlertCircle}   color="bg-amber-600" />
        <StatCard label="Upcoming Appts"       value={stats?.upcoming_appointments ?? 0} icon={CalendarCheck} color="bg-purple-600" />
        <StatCard label="Messages Today"       value={stats?.messages_today ?? 0}        icon={MessageSquare} color="bg-cyan-600" />
        <StatCard label="No-Shows Today"       value={stats?.noshows_today ?? 0}         icon={TrendingDown}  color="bg-red-600" />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">

        {/* Recent discharges */}
        <div className="xl:col-span-2 card">
          <h2 className="section-title">Recent Discharges</h2>
          {discharges.length === 0 ? (
            <p className="text-sm text-slate-400 text-center py-8">No discharges yet. Submit one via New Discharge.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs text-slate-500 border-b border-slate-100">
                    <th className="pb-2 font-semibold">Patient</th>
                    <th className="pb-2 font-semibold">Diagnosis</th>
                    <th className="pb-2 font-semibold">Doctor</th>
                    <th className="pb-2 font-semibold">Status</th>
                    <th className="pb-2 font-semibold">PDFs</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-50">
                  {discharges.map((d) => (
                    <tr key={d.id} className="hover:bg-slate-50">
                      <td className="py-2.5">
                        <div className="font-medium text-slate-800">{d.patient_name}</div>
                        <div className="text-xs text-slate-400">{d.phone_number}</div>
                      </td>
                      <td className="py-2.5 text-slate-600 max-w-[160px] truncate">{d.primary_diagnosis}</td>
                      <td className="py-2.5 text-slate-600">{d.doctor_name}</td>
                      <td className="py-2.5">
                        <span className={STATUS_STYLE[d.pipeline_status] || "badge badge-gray"}>
                          {d.pipeline_status}
                        </span>
                      </td>
                      <td className="py-2.5">
                        <div className="flex gap-1.5">
                          {d.summary_pdf_url && (
                            <a href={d.summary_pdf_url} target="_blank" rel="noreferrer"
                              className="text-xs text-brand-600 hover:underline">Summary</a>
                          )}
                          {d.invoice_pdf_url && (
                            <a href={d.invoice_pdf_url} target="_blank" rel="noreferrer"
                              className="text-xs text-brand-600 hover:underline">Invoice</a>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Live event feed */}
        <div className="card flex flex-col">
          <h2 className="section-title">Live Feed</h2>
          <div className="flex-1 space-y-2 overflow-y-auto max-h-72">
            {liveEvents.length === 0 ? (
              <p className="text-xs text-slate-400 text-center py-6">
                Waiting for events…
              </p>
            ) : (
              liveEvents.map((ev, i) => (
                <div key={i} className="flex items-start gap-2.5">
                  <div className={`mt-1.5 w-2 h-2 rounded-full shrink-0 ${eventColor(ev.type)}`} />
                  <div>
                    <div className="text-xs font-semibold text-slate-700">{eventLabel(ev.type)}</div>
                    <div className="text-xs text-slate-500 leading-snug">
                      {(ev.payload?.patient_name as string) || (ev.payload?.phone as string) || "—"}
                    </div>
                    <div className="text-[10px] text-slate-400">
                      {formatDistanceToNow(new Date(ev.ts), { addSuffix: true })}
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">

        {/* Open complaints */}
        <div className="card">
          <h2 className="section-title">Open Complaints</h2>
          {complaints.length === 0 ? (
            <p className="text-sm text-slate-400 text-center py-6">No open complaints.</p>
          ) : (
            <div className="space-y-2">
              {complaints.map((c) => (
                <div key={c.id} className={`rounded-lg p-3 border ${
                  c.urgency_flag ? "border-red-300 bg-red-50" : "border-slate-200 bg-slate-50"
                }`}>
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-semibold text-sm text-slate-800">{c.patient_name}</span>
                    <div className="flex gap-1.5">
                      {c.urgency_flag && <span className="badge badge-red">Urgent</span>}
                      <span className="badge badge-blue">{c.category}</span>
                    </div>
                  </div>
                  <p className="text-xs text-slate-600 line-clamp-2">{c.raw_text}</p>
                  <p className="text-[10px] text-slate-400 mt-1">
                    {formatDistanceToNow(new Date(c.created_at), { addSuffix: true })}
                  </p>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Recent WhatsApp messages */}
        <div className="card">
          <h2 className="section-title">Recent Messages</h2>
          {messages.length === 0 ? (
            <p className="text-sm text-slate-400 text-center py-6">No messages yet.</p>
          ) : (
            <div className="space-y-1.5 max-h-72 overflow-y-auto">
              {messages.map((m) => (
                <div key={m.id} className={`flex gap-2.5 items-start p-2.5 rounded-lg ${
                  m.direction === "inbound" ? "bg-slate-50" : "bg-brand-50"
                }`}>
                  <div className={`mt-0.5 w-2 h-2 rounded-full shrink-0 ${
                    m.direction === "inbound" ? "bg-slate-400" : "bg-brand-500"
                  }`} />
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-semibold text-slate-700 truncate">
                        {m.patient_name || m.phone_number}
                      </span>
                      <span className={`text-[10px] font-medium ${
                        m.direction === "inbound" ? "text-slate-400" : "text-brand-500"
                      }`}>
                        {m.direction === "inbound" ? "↓ received" : "↑ sent"}
                      </span>
                    </div>
                    <p className="text-xs text-slate-600 line-clamp-1 mt-0.5">{m.content}</p>
                  </div>
                  <div className="text-[10px] text-slate-400 shrink-0">
                    {formatDistanceToNow(new Date(m.sent_at), { addSuffix: true })}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
