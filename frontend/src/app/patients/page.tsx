"use client";

import { useEffect, useState, useCallback } from "react";
import { Search, Users, TrendingUp, TrendingDown, Minus, RefreshCw, ChevronRight } from "lucide-react";
import { getPatients } from "@/lib/api";

interface Patient {
  id: string;
  registration_number: string;
  name: string;
  age?: number;
  gender?: string;
  language_preference: string;
  phone_number: string;
  family_card?: string;
}

const LANG_LABEL: Record<string, string> = { en: "English", hi: "Hindi", te: "Telugu" };
const LANG_COLOR: Record<string, string> = {
  en: "bg-blue-100 text-blue-700",
  hi: "bg-orange-100 text-orange-700",
  te: "bg-teal-100 text-teal-700",
};

// Fetch risk for a patient inline (computed server-side by analytics endpoint)
function RiskBadge({ risk }: { risk?: string }) {
  if (!risk) return <span className="badge badge-gray">—</span>;
  const style: Record<string, string> = {
    high:   "bg-red-100 text-red-700",
    medium: "bg-amber-100 text-amber-700",
    low:    "bg-emerald-100 text-emerald-700",
  };
  return (
    <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold ${style[risk] || "badge-gray"}`}>
      {risk === "high"   && <TrendingUp  size={10} />}
      {risk === "medium" && <Minus       size={10} />}
      {risk === "low"    && <TrendingDown size={10} />}
      {risk.charAt(0).toUpperCase() + risk.slice(1)}
    </span>
  );
}

export default function PatientsPage() {
  const [patients,    setPatients]    = useState<Patient[]>([]);
  const [riskMap,     setRiskMap]     = useState<Record<string, string>>({});
  const [search,      setSearch]      = useState("");
  const [langFilter,  setLangFilter]  = useState("all");
  const [loading,     setLoading]     = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [pts, riskRows] = await Promise.all([
        getPatients() as Promise<Patient[]>,
        fetch("/api/analytics/patient-risk-table").then((r) => r.json()),
      ]);
      setPatients(pts);
      const rm: Record<string, string> = {};
      for (const row of riskRows as { name: string; risk: string }[]) {
        rm[row.name] = row.risk.toLowerCase();
      }
      setRiskMap(rm);
    } catch {
      /* ignore */
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const filtered = patients.filter((p) => {
    const q = search.toLowerCase();
    const matchSearch =
      !q ||
      p.name.toLowerCase().includes(q) ||
      p.phone_number?.includes(q) ||
      p.registration_number?.toLowerCase().includes(q);
    const matchLang = langFilter === "all" || p.language_preference === langFilter;
    return matchSearch && matchLang;
  });

  const stats = {
    total:  patients.length,
    high:   Object.values(riskMap).filter((r) => r === "high").length,
    medium: Object.values(riskMap).filter((r) => r === "medium").length,
    low:    Object.values(riskMap).filter((r) => r === "low").length,
  };

  return (
    <div className="p-6 space-y-5">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-800">Patients</h1>
          <p className="text-sm text-slate-500 mt-0.5">{patients.length} registered patients</p>
        </div>
        <button onClick={load} className="btn-secondary flex items-center gap-2 py-1.5">
          <RefreshCw size={14} className={loading ? "animate-spin" : ""} />
          Refresh
        </button>
      </div>

      {/* Risk summary */}
      <div className="grid grid-cols-4 gap-3">
        {[
          { label: "Total",  value: stats.total,  color: "border-l-brand-500  bg-brand-50",  text: "text-brand-700"  },
          { label: "High Risk",   value: stats.high,   color: "border-l-red-500    bg-red-50",    text: "text-red-700"    },
          { label: "Medium Risk", value: stats.medium, color: "border-l-amber-500  bg-amber-50",  text: "text-amber-700"  },
          { label: "Low Risk",    value: stats.low,    color: "border-l-emerald-500 bg-emerald-50", text: "text-emerald-700" },
        ].map((s) => (
          <div key={s.label}
            className={`rounded-xl border-l-4 p-4 ${s.color}`}>
            <div className={`text-2xl font-bold ${s.text}`}>{s.value}</div>
            <div className="text-xs font-medium text-slate-500 mt-0.5">{s.label}</div>
          </div>
        ))}
      </div>

      {/* Filters */}
      <div className="card flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            className="input pl-9"
            placeholder="Search by name, phone, or registration number…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <select
          className="input w-full sm:w-44"
          value={langFilter}
          onChange={(e) => setLangFilter(e.target.value)}
        >
          <option value="all">All Languages</option>
          <option value="en">English</option>
          <option value="hi">Hindi</option>
          <option value="te">Telugu</option>
        </select>
      </div>

      {/* Table */}
      <div className="card p-0 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 border-b border-slate-200">
              <tr className="text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">
                <th className="px-5 py-3.5">Patient</th>
                <th className="px-5 py-3.5">Registration</th>
                <th className="px-5 py-3.5">Age / Gender</th>
                <th className="px-5 py-3.5">Phone</th>
                <th className="px-5 py-3.5">Language</th>
                <th className="px-5 py-3.5">Family Card</th>
                <th className="px-5 py-3.5">Risk</th>
                <th className="px-5 py-3.5 w-10"></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                Array.from({ length: 6 }).map((_, i) => (
                  <tr key={i}>
                    {Array.from({ length: 8 }).map((_, j) => (
                      <td key={j} className="px-5 py-4">
                        <div className="h-4 bg-slate-200 animate-pulse rounded w-3/4" />
                      </td>
                    ))}
                  </tr>
                ))
              ) : filtered.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-5 py-12 text-center text-slate-400 text-sm">
                    {search ? "No patients match your search." : "No patients registered yet."}
                  </td>
                </tr>
              ) : (
                filtered.map((p) => (
                  <tr key={p.id} className="hover:bg-slate-50 transition-colors cursor-pointer">
                    <td className="px-5 py-3.5">
                      <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-full bg-brand-100 text-brand-700 flex items-center justify-center font-bold text-sm shrink-0">
                          {p.name[0]}
                        </div>
                        <span className="font-medium text-slate-800">{p.name}</span>
                      </div>
                    </td>
                    <td className="px-5 py-3.5 text-slate-500 font-mono text-xs">
                      {p.registration_number || "—"}
                    </td>
                    <td className="px-5 py-3.5 text-slate-600">
                      {p.age ? `${p.age}y` : "—"} {p.gender ? `· ${p.gender[0]}` : ""}
                    </td>
                    <td className="px-5 py-3.5 text-slate-600 font-mono text-xs">
                      {p.phone_number || "—"}
                    </td>
                    <td className="px-5 py-3.5">
                      <span className={`badge text-xs ${LANG_COLOR[p.language_preference] || "badge-gray"}`}>
                        {LANG_LABEL[p.language_preference] || p.language_preference}
                      </span>
                    </td>
                    <td className="px-5 py-3.5 text-slate-500 text-xs font-mono">
                      {p.family_card || "—"}
                    </td>
                    <td className="px-5 py-3.5">
                      <RiskBadge risk={riskMap[p.name]} />
                    </td>
                    <td className="px-5 py-3.5">
                      <ChevronRight size={16} className="text-slate-300" />
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        {filtered.length > 0 && (
          <div className="px-5 py-3 bg-slate-50 border-t border-slate-100 text-xs text-slate-500">
            Showing {filtered.length} of {patients.length} patients
          </div>
        )}
      </div>
    </div>
  );
}
