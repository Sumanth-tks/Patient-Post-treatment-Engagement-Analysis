"use client";

import { useEffect, useState, useCallback } from "react";
import {
  AreaChart, Area, BarChart, Bar, PieChart, Pie, Cell,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  ResponsiveContainer,
} from "recharts";
import {
  TrendingUp, TrendingDown, Minus, RefreshCw,
  Star, Calendar, MessageSquare, Activity,
} from "lucide-react";
import {
  getAnalyticsOverview, getAppointmentOutcomes, getRiskDistribution,
  getComplaintCategories, getFeedbackRatings, getMessageVolume,
  getLanguageDistribution, getPipelineStatus, getPatientRiskTable,
} from "@/lib/api";

// ── Colour palettes ───────────────────────────────────────────
const C = {
  blue:   "#2563eb",
  green:  "#16a34a",
  red:    "#dc2626",
  amber:  "#d97706",
  purple: "#7c3aed",
  teal:   "#0d9488",
  sky:    "#0284c7",
  rose:   "#e11d48",
};

const RISK_COLORS: Record<string, string> = {
  High:   C.red,
  Medium: C.amber,
  Low:    C.green,
};

const LANG_COLORS = [C.blue, C.teal, C.purple, C.amber];
const PIPE_COLORS = [C.green, C.blue, C.sky, C.amber, C.red, "#94a3b8"];

const RATING_COLORS: Record<string, string> = {
  Poor:      C.red,
  Okay:      C.amber,
  Good:      C.teal,
  Excellent: C.green,
};

// ── Types ─────────────────────────────────────────────────────
interface KPI  { value: number; trend: number | null }
interface Overview { discharges: KPI; avg_rating: KPI; noshow_rate: KPI; response_rate: KPI }
interface RiskRow { name: string; attended: number; no_show: number; upcoming: number; risk: string; language: string }

// ── Reusable primitives ───────────────────────────────────────
function ChartCard({ title, subtitle, children, className = "" }: {
  title: string; subtitle?: string;
  children: React.ReactNode; className?: string;
}) {
  return (
    <div className={`bg-white rounded-2xl border border-slate-200 shadow-sm p-5 ${className}`}>
      <div className="mb-4">
        <h3 className="font-semibold text-slate-800 text-sm">{title}</h3>
        {subtitle && <p className="text-xs text-slate-400 mt-0.5">{subtitle}</p>}
      </div>
      {children}
    </div>
  );
}

function KpiCard({ label, value, unit = "", trend, icon: Icon, gradient }: {
  label: string; value: number | string; unit?: string;
  trend: number | null; icon: React.ElementType; gradient: string;
}) {
  const up   = trend !== null && trend > 0;
  const down = trend !== null && trend < 0;
  return (
    <div className={`rounded-2xl p-5 text-white shadow-sm ${gradient}`}>
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-medium opacity-80 uppercase tracking-wide">{label}</p>
          <p className="text-3xl font-bold mt-1.5 leading-none">
            {value}<span className="text-lg font-semibold ml-0.5 opacity-90">{unit}</span>
          </p>
          <div className="flex items-center gap-1 mt-2 h-5">
            {trend === null ? (
              <span className="text-xs opacity-70">Last 30 days</span>
            ) : up ? (
              <>
                <TrendingUp size={13} />
                <span className="text-xs font-medium">+{trend}% vs prev month</span>
              </>
            ) : down ? (
              <>
                <TrendingDown size={13} />
                <span className="text-xs font-medium">{trend}% vs prev month</span>
              </>
            ) : (
              <>
                <Minus size={13} />
                <span className="text-xs opacity-70">No change</span>
              </>
            )}
          </div>
        </div>
        <div className="p-2.5 bg-white/20 rounded-xl">
          <Icon size={20} />
        </div>
      </div>
    </div>
  );
}

function EmptyChart({ message = "No data yet" }: { message?: string }) {
  return (
    <div className="flex items-center justify-center h-48 text-slate-400 text-sm">
      {message}
    </div>
  );
}

// ── Custom tooltip ────────────────────────────────────────────
const CustomTooltip = ({ active, payload, label }: {
  active?: boolean; payload?: { name: string; value: number; color: string }[]; label?: string;
}) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-white border border-slate-200 rounded-xl shadow-lg p-3 text-sm">
      <p className="font-semibold text-slate-700 mb-1.5">{label}</p>
      {payload.map((p) => (
        <div key={p.name} className="flex items-center gap-2">
          <div className="w-2 h-2 rounded-full" style={{ background: p.color }} />
          <span className="text-slate-500">{p.name}:</span>
          <span className="font-semibold text-slate-800">{p.value}</span>
        </div>
      ))}
    </div>
  );
};

const PieTooltip = ({ active, payload }: {
  active?: boolean; payload?: { name: string; value: number }[];
}) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-white border border-slate-200 rounded-xl shadow-lg p-3 text-sm">
      <span className="font-semibold text-slate-800">{payload[0].name}: </span>
      <span className="text-slate-600">{payload[0].value}</span>
    </div>
  );
};

// ── Risk badge ────────────────────────────────────────────────
function RiskBadge({ risk }: { risk: string }) {
  const s: Record<string, string> = {
    High:   "bg-red-100 text-red-700",
    Medium: "bg-amber-100 text-amber-700",
    Low:    "bg-emerald-100 text-emerald-700",
  };
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold ${s[risk] || "bg-slate-100 text-slate-600"}`}>
      {risk}
    </span>
  );
}

// ── Day range picker ──────────────────────────────────────────
function RangePicker({ value, onChange }: { value: number; onChange: (v: number) => void }) {
  return (
    <div className="flex items-center gap-1 bg-slate-100 rounded-lg p-0.5">
      {[7, 14, 30].map((d) => (
        <button
          key={d}
          onClick={() => onChange(d)}
          className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-colors ${
            value === d
              ? "bg-white shadow-sm text-slate-800"
              : "text-slate-500 hover:text-slate-700"
          }`}
        >
          {d}d
        </button>
      ))}
    </div>
  );
}

// ── Main page ─────────────────────────────────────────────────
export default function AnalyticsPage() {
  const [overview,    setOverview]    = useState<Overview | null>(null);
  const [outcomes,    setOutcomes]    = useState<unknown[]>([]);
  const [risk,        setRisk]        = useState<unknown[]>([]);
  const [complaints,  setComplaints]  = useState<unknown[]>([]);
  const [ratings,     setRatings]     = useState<unknown[]>([]);
  const [messages,    setMessages]    = useState<unknown[]>([]);
  const [languages,   setLanguages]   = useState<unknown[]>([]);
  const [pipeline,    setPipeline]    = useState<unknown[]>([]);
  const [riskTable,   setRiskTable]   = useState<RiskRow[]>([]);
  const [loading,     setLoading]     = useState(true);
  const [outcomeDays, setOutcomeDays] = useState(30);
  const [msgDays,     setMsgDays]     = useState(14);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [ov, oc, rk, cp, rt, ms, lg, pl, tb] = await Promise.all([
        getAnalyticsOverview(),
        getAppointmentOutcomes(outcomeDays),
        getRiskDistribution(),
        getComplaintCategories(),
        getFeedbackRatings(),
        getMessageVolume(msgDays),
        getLanguageDistribution(),
        getPipelineStatus(),
        getPatientRiskTable(),
      ]);
      setOverview(ov as Overview);
      setOutcomes(oc);
      setRisk(rk);
      setComplaints(cp);
      setRatings(rt);
      setMessages(ms);
      setLanguages(lg);
      setPipeline(pl);
      setRiskTable(tb as RiskRow[]);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  }, [outcomeDays, msgDays]);

  useEffect(() => { load(); }, [load]);

  const kpis = overview
    ? [
        { label: "Discharges",    value: overview.discharges.value,
          unit: "", trend: overview.discharges.trend,
          icon: Activity, gradient: "bg-gradient-to-br from-blue-600 to-blue-500" },
        { label: "Avg Feedback",  value: overview.avg_rating.value.toFixed(1),
          unit: " / 4", trend: null,
          icon: Star, gradient: "bg-gradient-to-br from-emerald-600 to-teal-500" },
        { label: "No-Show Rate",  value: overview.noshow_rate.value,
          unit: "%", trend: overview.noshow_rate.trend,
          icon: Calendar, gradient: "bg-gradient-to-br from-rose-600 to-red-500" },
        { label: "Response Rate", value: overview.response_rate.value,
          unit: "%", trend: null,
          icon: MessageSquare, gradient: "bg-gradient-to-br from-violet-600 to-purple-500" },
      ]
    : [];

  return (
    <div className="p-6 space-y-6 min-h-screen">

      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-800">Analytics</h1>
          <p className="text-sm text-slate-500 mt-0.5">Patient engagement insights · Last 30 days</p>
        </div>
        <button onClick={load} disabled={loading}
          className="btn-secondary flex items-center gap-2 py-1.5">
          <RefreshCw size={14} className={loading ? "animate-spin" : ""} />
          {loading ? "Loading…" : "Refresh"}
        </button>
      </div>

      {/* KPI cards */}
      <div className="grid grid-cols-2 xl:grid-cols-4 gap-4">
        {loading
          ? Array.from({ length: 4 }).map((_, i) => (
              <div key={i} className="h-32 bg-slate-200 animate-pulse rounded-2xl" />
            ))
          : kpis.map((k) => <KpiCard key={k.label} {...k} />)
        }
      </div>

      {/* Row 2: Appointment outcomes + Risk distribution */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
        <ChartCard
          title="Appointment Outcomes"
          subtitle="Attended vs no-shows over time"
          className="xl:col-span-2"
        >
          <div className="flex justify-end mb-3">
            <RangePicker value={outcomeDays} onChange={setOutcomeDays} />
          </div>
          {outcomes.length === 0
            ? <EmptyChart message="No historical appointments found" />
            : (
              <ResponsiveContainer width="100%" height={240}>
                <AreaChart data={outcomes as []} margin={{ top: 4, right: 8, bottom: 0, left: -10 }}>
                  <defs>
                    <linearGradient id="gAttended" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%"  stopColor={C.green} stopOpacity={0.2} />
                      <stop offset="95%" stopColor={C.green} stopOpacity={0} />
                    </linearGradient>
                    <linearGradient id="gNoShow" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%"  stopColor={C.red} stopOpacity={0.2} />
                      <stop offset="95%" stopColor={C.red} stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                  <XAxis dataKey="date" tick={{ fontSize: 10, fill: "#94a3b8" }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fontSize: 10, fill: "#94a3b8" }} axisLine={false} tickLine={false} allowDecimals={false} />
                  <Tooltip content={<CustomTooltip />} />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Area type="monotone" dataKey="attended" name="Attended"
                    stroke={C.green} strokeWidth={2} fill="url(#gAttended)" />
                  <Area type="monotone" dataKey="no_show" name="No-Show"
                    stroke={C.red} strokeWidth={2} fill="url(#gNoShow)" />
                </AreaChart>
              </ResponsiveContainer>
            )
          }
        </ChartCard>

        <ChartCard title="No-Show Risk" subtitle="Patient risk distribution">
          {risk.length === 0
            ? <EmptyChart />
            : (
              <>
                <ResponsiveContainer width="100%" height={180}>
                  <PieChart>
                    <Pie data={risk as []} cx="50%" cy="50%"
                      innerRadius={52} outerRadius={76} paddingAngle={3} dataKey="value">
                      {(risk as { name: string }[]).map((e, i) => (
                        <Cell key={i} fill={RISK_COLORS[e.name] || "#94a3b8"} />
                      ))}
                    </Pie>
                    <Tooltip content={<PieTooltip />} />
                  </PieChart>
                </ResponsiveContainer>
                <div className="flex justify-center gap-4 mt-1">
                  {(risk as { name: string; value: number }[]).map((r) => (
                    <div key={r.name} className="flex items-center gap-1.5 text-xs">
                      <div className="w-2.5 h-2.5 rounded-full"
                        style={{ background: RISK_COLORS[r.name] }} />
                      <span className="text-slate-600">{r.name}</span>
                      <span className="font-bold text-slate-800">{r.value}</span>
                    </div>
                  ))}
                </div>
              </>
            )
          }
        </ChartCard>
      </div>

      {/* Row 3: Complaint categories + Feedback ratings */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
        <ChartCard title="Complaint Categories" subtitle="Breakdown of patient complaints">
          {complaints.length === 0
            ? <EmptyChart message="No complaints recorded yet" />
            : (
              <ResponsiveContainer width="100%" height={220}>
                <BarChart data={complaints as []} layout="vertical"
                  margin={{ top: 0, right: 16, bottom: 0, left: 16 }}>
                  <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#f1f5f9" />
                  <XAxis type="number" tick={{ fontSize: 10, fill: "#94a3b8" }}
                    axisLine={false} tickLine={false} allowDecimals={false} />
                  <YAxis type="category" dataKey="category"
                    tick={{ fontSize: 11, fill: "#475569" }} axisLine={false} tickLine={false} width={70} />
                  <Tooltip content={<CustomTooltip />} />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Bar dataKey="total" name="Total" fill={C.blue} radius={[0, 4, 4, 0]} barSize={14} />
                  <Bar dataKey="urgent" name="Urgent" fill={C.red} radius={[0, 4, 4, 0]} barSize={14} />
                </BarChart>
              </ResponsiveContainer>
            )
          }
        </ChartCard>

        <ChartCard title="Patient Feedback" subtitle="Rating distribution (1 = Poor, 4 = Excellent)">
          {ratings.length === 0
            ? <EmptyChart message="No feedback collected yet" />
            : (
              <ResponsiveContainer width="100%" height={220}>
                <BarChart data={ratings as []} margin={{ top: 4, right: 8, bottom: 0, left: -10 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                  <XAxis dataKey="rating" tick={{ fontSize: 11, fill: "#475569" }}
                    axisLine={false} tickLine={false} />
                  <YAxis tick={{ fontSize: 10, fill: "#94a3b8" }} axisLine={false}
                    tickLine={false} allowDecimals={false} />
                  <Tooltip content={<CustomTooltip />} />
                  <Bar dataKey="count" name="Responses" radius={[6, 6, 0, 0]} barSize={40}>
                    {(ratings as { rating: string }[]).map((r, i) => (
                      <Cell key={i} fill={RATING_COLORS[r.rating] || C.blue} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            )
          }
        </ChartCard>
      </div>

      {/* Row 4: Message volume + Language + Pipeline */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
        <ChartCard title="Message Volume" subtitle="Inbound vs outbound messages"
          className="xl:col-span-1">
          <div className="flex justify-end mb-3">
            <RangePicker value={msgDays} onChange={setMsgDays} />
          </div>
          {messages.length === 0
            ? <EmptyChart />
            : (
              <ResponsiveContainer width="100%" height={200}>
                <AreaChart data={messages as []} margin={{ top: 4, right: 4, bottom: 0, left: -20 }}>
                  <defs>
                    <linearGradient id="gOut" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%"  stopColor={C.blue} stopOpacity={0.2} />
                      <stop offset="95%" stopColor={C.blue} stopOpacity={0} />
                    </linearGradient>
                    <linearGradient id="gIn" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%"  stopColor={C.teal} stopOpacity={0.2} />
                      <stop offset="95%" stopColor={C.teal} stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                  <XAxis dataKey="date" tick={{ fontSize: 9, fill: "#94a3b8" }}
                    axisLine={false} tickLine={false} />
                  <YAxis tick={{ fontSize: 9, fill: "#94a3b8" }} axisLine={false}
                    tickLine={false} allowDecimals={false} />
                  <Tooltip content={<CustomTooltip />} />
                  <Legend wrapperStyle={{ fontSize: 10 }} />
                  <Area type="monotone" dataKey="outbound" name="Sent"
                    stroke={C.blue} strokeWidth={2} fill="url(#gOut)" />
                  <Area type="monotone" dataKey="inbound" name="Received"
                    stroke={C.teal} strokeWidth={2} fill="url(#gIn)" />
                </AreaChart>
              </ResponsiveContainer>
            )
          }
        </ChartCard>

        <ChartCard title="Language Distribution" subtitle="Patient preferred language">
          {languages.length === 0
            ? <EmptyChart />
            : (
              <>
                <ResponsiveContainer width="100%" height={160}>
                  <PieChart>
                    <Pie data={languages as []} cx="50%" cy="50%"
                      innerRadius={42} outerRadius={65} paddingAngle={3} dataKey="value">
                      {(languages as unknown[]).map((_, i) => (
                        <Cell key={i} fill={LANG_COLORS[i % LANG_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip content={<PieTooltip />} />
                  </PieChart>
                </ResponsiveContainer>
                <div className="grid grid-cols-1 gap-1 mt-2">
                  {(languages as { name: string; value: number }[]).map((l, i) => (
                    <div key={l.name} className="flex items-center justify-between text-xs">
                      <div className="flex items-center gap-1.5">
                        <div className="w-2.5 h-2.5 rounded-full"
                          style={{ background: LANG_COLORS[i % LANG_COLORS.length] }} />
                        <span className="text-slate-600">{l.name}</span>
                      </div>
                      <span className="font-semibold text-slate-800">{l.value}</span>
                    </div>
                  ))}
                </div>
              </>
            )
          }
        </ChartCard>

        <ChartCard title="Discharge Pipeline" subtitle="Status breakdown">
          {pipeline.length === 0
            ? <EmptyChart />
            : (
              <>
                <ResponsiveContainer width="100%" height={160}>
                  <PieChart>
                    <Pie data={pipeline as []} cx="50%" cy="50%"
                      innerRadius={42} outerRadius={65} paddingAngle={3} dataKey="value">
                      {(pipeline as unknown[]).map((_, i) => (
                        <Cell key={i} fill={PIPE_COLORS[i % PIPE_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip content={<PieTooltip />} />
                  </PieChart>
                </ResponsiveContainer>
                <div className="grid grid-cols-1 gap-1 mt-2">
                  {(pipeline as { name: string; value: number }[]).map((p, i) => (
                    <div key={p.name} className="flex items-center justify-between text-xs">
                      <div className="flex items-center gap-1.5">
                        <div className="w-2.5 h-2.5 rounded-full"
                          style={{ background: PIPE_COLORS[i % PIPE_COLORS.length] }} />
                        <span className="text-slate-600">{p.name}</span>
                      </div>
                      <span className="font-semibold text-slate-800">{p.value}</span>
                    </div>
                  ))}
                </div>
              </>
            )
          }
        </ChartCard>
      </div>

      {/* Row 5: Patient risk table */}
      <ChartCard title="Patient Risk Overview"
        subtitle="No-show risk per patient based on appointment history">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-slate-500 border-b border-slate-100">
                <th className="pb-2.5 font-semibold pr-4">Patient</th>
                <th className="pb-2.5 font-semibold pr-4">Language</th>
                <th className="pb-2.5 font-semibold pr-4 text-center">Attended</th>
                <th className="pb-2.5 font-semibold pr-4 text-center">No-Show</th>
                <th className="pb-2.5 font-semibold pr-4 text-center">Upcoming</th>
                <th className="pb-2.5 font-semibold pr-4 text-center">Rate</th>
                <th className="pb-2.5 font-semibold">Risk</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-50">
              {riskTable.length === 0
                ? (
                  <tr>
                    <td colSpan={7} className="py-8 text-center text-slate-400 text-sm">
                      No patient data available
                    </td>
                  </tr>
                )
                : riskTable.map((p) => {
                    const total = p.attended + p.no_show;
                    const rate  = total > 0 ? Math.round((p.no_show / total) * 100) : 0;
                    return (
                      <tr key={p.name} className="hover:bg-slate-50 transition-colors">
                        <td className="py-3 pr-4 font-medium text-slate-800">{p.name}</td>
                        <td className="py-3 pr-4">
                          <span className="badge badge-blue text-[10px]">{p.language}</span>
                        </td>
                        <td className="py-3 pr-4 text-center text-emerald-700 font-semibold">
                          {p.attended}
                        </td>
                        <td className="py-3 pr-4 text-center text-red-600 font-semibold">
                          {p.no_show}
                        </td>
                        <td className="py-3 pr-4 text-center text-slate-500">
                          {p.upcoming}
                        </td>
                        <td className="py-3 pr-4 text-center">
                          <div className="flex items-center justify-center gap-1.5">
                            <div className="w-16 h-1.5 bg-slate-100 rounded-full overflow-hidden">
                              <div
                                className="h-full rounded-full transition-all"
                                style={{
                                  width: `${rate}%`,
                                  background: rate >= 60 ? C.red : rate >= 25 ? C.amber : C.green,
                                }}
                              />
                            </div>
                            <span className="text-xs text-slate-500 w-8">{rate}%</span>
                          </div>
                        </td>
                        <td className="py-3">
                          <RiskBadge risk={p.risk} />
                        </td>
                      </tr>
                    );
                  })
              }
            </tbody>
          </table>
        </div>
      </ChartCard>

    </div>
  );
}
