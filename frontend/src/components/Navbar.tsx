"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard, FilePlus, FlaskConical, BarChart3,
  Users, AlertCircle, BrainCircuit, Heart, Network,
} from "lucide-react";

const NAV = [
  { href: "/",           label: "Dashboard",      icon: LayoutDashboard, group: "main"     },
  { href: "/discharge",  label: "New Discharge",  icon: FilePlus,        group: "main"     },
  { href: "/patients",   label: "Patients",       icon: Users,           group: "main"     },
  { href: "/complaints", label: "Complaints",     icon: AlertCircle,     group: "main"     },
  { href: "/analytics",  label: "Analytics",      icon: BarChart3,       group: "insights" },
  { href: "/graph",      label: "Network Graph",  icon: Network,         group: "insights" },
  { href: "/demo",       label: "Demo Controller",icon: FlaskConical,    group: "tools"    },
];

const GROUP_LABELS: Record<string, string> = {
  main:     "Main",
  insights: "Insights",
  tools:    "Tools",
};

export default function Navbar() {
  const pathname = usePathname();
  const groups   = Array.from(new Set(NAV.map((n) => n.group)));

  return (
    <aside className="w-60 min-h-screen bg-brand-800 flex flex-col shrink-0 select-none">
      {/* Logo */}
      <div className="px-5 py-5 border-b border-white/10">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-brand-400 flex items-center justify-center">
            <Heart size={16} className="text-white" />
          </div>
          <div>
            <div className="text-white font-bold text-sm leading-tight">PatientConnect</div>
            <div className="text-brand-300 text-xs">Engagement System</div>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-4 overflow-y-auto">
        {groups.map((group) => (
          <div key={group}>
            <p className="px-3 mb-1 text-[10px] font-bold uppercase tracking-widest text-brand-400">
              {GROUP_LABELS[group]}
            </p>
            <div className="space-y-0.5">
              {NAV.filter((n) => n.group === group).map(({ href, label, icon: Icon }) => {
                const active = pathname === href;
                return (
                  <Link
                    key={href}
                    href={href}
                    className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                      active
                        ? "bg-brand-600 text-white shadow-sm"
                        : "text-brand-300 hover:bg-white/10 hover:text-white"
                    }`}
                  >
                    <Icon size={15} />
                    {label}
                  </Link>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      {/* ML status chip */}
      <div className="px-4 pb-3">
        <MLStatusChip />
      </div>

      {/* Bottom info */}
      <div className="px-5 py-4 border-t border-white/10">
        <div className="text-brand-300 text-xs">
          <div className="font-semibold text-white text-xs mb-0.5">City General Hospital</div>
          <div>Phase 3 · v1.0</div>
        </div>
      </div>
    </aside>
  );
}

function MLStatusChip() {
  const [status, setStatus] = React.useState<"loading"|"trained"|"untrained">("loading");
  const [auc,    setAuc]    = React.useState<number | null>(null);

  React.useEffect(() => {
    fetch("/api/ml/metrics")
      .then((r) => r.json())
      .then((d) => {
        if (d.model_exists) {
          setStatus("trained");
          setAuc(d.metrics?.auc ?? null);
        } else {
          setStatus("untrained");
        }
      })
      .catch(() => setStatus("untrained"));
  }, []);

  const trainNow = async () => {
    setStatus("loading");
    await fetch("/api/ml/train/sync", { method: "POST" }).catch(() => {});
    setStatus("loading");
    setTimeout(() => {
      fetch("/api/ml/metrics")
        .then((r) => r.json())
        .then((d) => {
          setStatus(d.model_exists ? "trained" : "untrained");
          setAuc(d.metrics?.auc ?? null);
        })
        .catch(() => setStatus("untrained"));
    }, 3000);
  };

  if (status === "loading") {
    return (
      <div className="flex items-center gap-2 bg-white/5 rounded-lg px-3 py-2">
        <BrainCircuit size={13} className="text-brand-300 animate-pulse" />
        <span className="text-xs text-brand-300">Checking ML…</span>
      </div>
    );
  }

  if (status === "trained") {
    return (
      <div className="flex items-center gap-2 bg-emerald-900/30 border border-emerald-700/30 rounded-lg px-3 py-2">
        <BrainCircuit size={13} className="text-emerald-400" />
        <div>
          <div className="text-xs text-emerald-400 font-semibold">XGBoost Active</div>
          {auc !== null && (
            <div className="text-[10px] text-emerald-500">AUC {auc.toFixed(3)}</div>
          )}
        </div>
      </div>
    );
  }

  return (
    <button
      onClick={trainNow}
      className="w-full flex items-center gap-2 bg-amber-900/30 border border-amber-700/30 hover:bg-amber-900/50 rounded-lg px-3 py-2 transition-colors"
    >
      <BrainCircuit size={13} className="text-amber-400" />
      <div className="text-left">
        <div className="text-xs text-amber-400 font-semibold">ML Not Trained</div>
        <div className="text-[10px] text-amber-500">Click to train now</div>
      </div>
    </button>
  );
}

// Need React import for the hook in the same file
import React from "react";
