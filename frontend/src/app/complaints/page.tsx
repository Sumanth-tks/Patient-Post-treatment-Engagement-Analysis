"use client";

import { useEffect, useState, useCallback } from "react";
import { AlertCircle, CheckCircle, Clock, RefreshCw, Filter } from "lucide-react";
import { formatDistanceToNow, format } from "date-fns";
import { getComplaints } from "@/lib/api";

interface Complaint {
  id: string;
  patient_name: string;
  phone_number: string;
  category: string;
  urgency_flag: boolean;
  status: string;
  raw_text: string;
  summary_text?: string;
  created_at: string;
}

const CATEGORY_COLOR: Record<string, string> = {
  Billing:  "bg-blue-100 text-blue-700",
  Staff:    "bg-purple-100 text-purple-700",
  Clinical: "bg-red-100 text-red-700",
  Facility: "bg-teal-100 text-teal-700",
  General:  "bg-slate-100 text-slate-600",
};

const STATUS_CONFIG: Record<string, { label: string; icon: React.ElementType; class: string }> = {
  open:     { label: "Open",     icon: AlertCircle,   class: "text-amber-600 bg-amber-50 border-amber-200" },
  resolved: { label: "Resolved", icon: CheckCircle,   class: "text-emerald-600 bg-emerald-50 border-emerald-200" },
  pending:  { label: "Pending",  icon: Clock,         class: "text-blue-600 bg-blue-50 border-blue-200" },
};

async function resolveComplaint(id: string) {
  await fetch(`/api/dashboard/complaints/${id}/resolve`, { method: "PATCH" });
}

export default function ComplaintsPage() {
  const [complaints,  setComplaints]  = useState<Complaint[]>([]);
  const [statusFilter,setStatusFilter]= useState("open");
  const [catFilter,   setCatFilter]   = useState("all");
  const [loading,     setLoading]     = useState(true);
  const [resolving,   setResolving]   = useState<string | null>(null);
  const [expanded,    setExpanded]    = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const data = await getComplaints(statusFilter);
      setComplaints(data as Complaint[]);
    } catch {
      /* ignore */
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => { load(); }, [load]);

  const categories = ["all", ...Array.from(new Set(complaints.map((c) => c.category.toLowerCase())))];

  const filtered = complaints.filter(
    (c) => catFilter === "all" || c.category.toLowerCase() === catFilter
  );

  const urgent   = filtered.filter((c) => c.urgency_flag);
  const nonUrgent = filtered.filter((c) => !c.urgency_flag);
  const displayed = [...urgent, ...nonUrgent];

  const handleResolve = async (id: string) => {
    setResolving(id);
    try {
      await fetch(`/api/dashboard/complaints/${id}/resolve`, { method: "PATCH" });
      await load();
    } catch {
      /* ignore */
    } finally {
      setResolving(null);
    }
  };

  const counts = {
    open:     complaints.filter((c) => c.status === "open").length,
    urgent:   complaints.filter((c) => c.urgency_flag).length,
    resolved: complaints.filter((c) => c.status === "resolved").length,
  };

  return (
    <div className="p-6 space-y-5">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-800">Complaints</h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Patient feedback requiring attention
          </p>
        </div>
        <button onClick={load} className="btn-secondary flex items-center gap-2 py-1.5">
          <RefreshCw size={14} className={loading ? "animate-spin" : ""} />
          Refresh
        </button>
      </div>

      {/* Summary cards */}
      <div className="grid grid-cols-3 gap-4">
        {[
          { label: "Open",      value: counts.open,     color: "border-l-amber-500  bg-amber-50",   text: "text-amber-700"  },
          { label: "Urgent",    value: counts.urgent,   color: "border-l-red-500    bg-red-50",     text: "text-red-700"    },
          { label: "Resolved",  value: counts.resolved, color: "border-l-emerald-500 bg-emerald-50", text: "text-emerald-700" },
        ].map((s) => (
          <div key={s.label} className={`rounded-xl border-l-4 p-4 ${s.color}`}>
            <div className={`text-2xl font-bold ${s.text}`}>{s.value}</div>
            <div className="text-xs font-medium text-slate-500 mt-0.5">{s.label}</div>
          </div>
        ))}
      </div>

      {/* Filters */}
      <div className="card flex flex-col sm:flex-row gap-3 items-start sm:items-center">
        <div className="flex items-center gap-2 text-xs font-semibold text-slate-500 uppercase tracking-wide">
          <Filter size={13} /> Status
        </div>
        <div className="flex gap-1.5 flex-wrap">
          {["open", "resolved", "pending"].map((s) => (
            <button
              key={s}
              onClick={() => setStatusFilter(s)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors border ${
                statusFilter === s
                  ? "bg-brand-600 text-white border-brand-600"
                  : "bg-white text-slate-600 border-slate-200 hover:border-brand-300"
              }`}
            >
              {s.charAt(0).toUpperCase() + s.slice(1)}
            </button>
          ))}
        </div>
        <div className="sm:ml-auto flex items-center gap-2">
          <span className="text-xs font-semibold text-slate-500 uppercase tracking-wide">Category</span>
          <select
            className="input w-36 text-xs py-1.5"
            value={catFilter}
            onChange={(e) => setCatFilter(e.target.value)}
          >
            {categories.map((c) => (
              <option key={c} value={c}>
                {c === "all" ? "All Categories" : c.charAt(0).toUpperCase() + c.slice(1)}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Complaint cards */}
      {loading ? (
        <div className="space-y-3">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="card h-28 animate-pulse bg-slate-100" />
          ))}
        </div>
      ) : displayed.length === 0 ? (
        <div className="card text-center py-16">
          <CheckCircle size={40} className="mx-auto text-emerald-400 mb-3" />
          <p className="text-slate-600 font-medium">No {statusFilter} complaints</p>
          <p className="text-slate-400 text-sm mt-1">Great job keeping up with patient feedback.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {displayed.map((c) => {
            const isOpen     = expanded === c.id;
            const statusConf = STATUS_CONFIG[c.status] || STATUS_CONFIG["open"];
            const StatusIcon = statusConf.icon;

            return (
              <div
                key={c.id}
                className={`rounded-2xl border shadow-sm overflow-hidden transition-all ${
                  c.urgency_flag
                    ? "border-red-300 bg-red-50"
                    : "border-slate-200 bg-white"
                }`}
              >
                {/* Card header */}
                <div
                  className="flex items-start gap-4 p-4 cursor-pointer"
                  onClick={() => setExpanded(isOpen ? null : c.id)}
                >
                  <div className={`mt-0.5 p-2 rounded-lg ${c.urgency_flag ? "bg-red-100" : "bg-slate-100"}`}>
                    <AlertCircle
                      size={16}
                      className={c.urgency_flag ? "text-red-600" : "text-slate-500"}
                    />
                  </div>

                  <div className="flex-1 min-w-0">
                    <div className="flex flex-wrap items-center gap-2 mb-1">
                      <span className="font-semibold text-slate-800 text-sm">{c.patient_name}</span>
                      {c.urgency_flag && (
                        <span className="badge bg-red-600 text-white text-[10px] px-2">URGENT</span>
                      )}
                      <span className={`badge text-[10px] ${CATEGORY_COLOR[c.category] || CATEGORY_COLOR.General}`}>
                        {c.category}
                      </span>
                      <span className={`inline-flex items-center gap-1 text-[10px] font-semibold px-2 py-0.5 rounded-full border ${statusConf.class}`}>
                        <StatusIcon size={9} />
                        {statusConf.label}
                      </span>
                    </div>
                    <p className={`text-sm text-slate-700 ${!isOpen ? "line-clamp-2" : ""}`}>
                      {c.raw_text}
                    </p>
                    {c.summary_text && (
                      <p className="text-xs text-slate-500 mt-1.5 italic">
                        <span className="font-semibold not-italic text-slate-600">AI Summary: </span>
                        {c.summary_text}
                      </p>
                    )}
                  </div>

                  <div className="text-right shrink-0 text-xs text-slate-400 space-y-0.5">
                    <div className="font-mono">{c.phone_number}</div>
                    <div>{formatDistanceToNow(new Date(c.created_at), { addSuffix: true })}</div>
                    <div className="text-[10px]">{format(new Date(c.created_at), "dd MMM, hh:mm a")}</div>
                  </div>
                </div>

                {/* Expanded actions */}
                {isOpen && (
                  <div className="px-4 pb-4 pt-0 border-t border-slate-100 mt-1 flex items-center justify-between">
                    <div className="text-xs text-slate-500">
                      ID: <span className="font-mono">{c.id.slice(0, 8).toUpperCase()}</span>
                    </div>
                    {c.status === "open" && (
                      <button
                        onClick={() => handleResolve(c.id)}
                        disabled={resolving === c.id}
                        className="btn-primary py-1.5 text-xs flex items-center gap-1.5"
                      >
                        <CheckCircle size={13} />
                        {resolving === c.id ? "Resolving…" : "Mark Resolved"}
                      </button>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
