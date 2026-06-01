"use client";

import { useEffect, useState, useRef } from "react";
import { formatDistanceToNow, format } from "date-fns";
import {
  Send, FileText, MessageSquare, CalendarX, RotateCcw,
  ThumbsUp, AlertTriangle, ChevronDown, Loader2,
} from "lucide-react";
import { getRecentDischarges, getRecentMessages, simulateReply, demoTrigger } from "@/lib/api";
import { createEventSource } from "@/lib/api";
import type { Discharge, WaMessage } from "@/types";

const QUICK_REPLIES = [
  { label: "Rating: Good",       message: "3",                          color: "btn-secondary" },
  { label: "Rating: Excellent",  message: "4",                          color: "btn-secondary" },
  { label: "Reschedule",         message: "I want to reschedule",       color: "btn-secondary" },
  { label: "Confirm Appt",       message: "confirm",                    color: "btn-secondary" },
  { label: "Billing Complaint",  message: "The bill seems too high, I want to dispute this charge", color: "btn-secondary" },
  { label: "Urgency Signal",     message: "I have severe chest pain",   color: "btn-danger" },
  { label: "Select Slot 1",      message: "1",                          color: "btn-secondary" },
  { label: "General Thanks",     message: "Thank you doctor, feeling better now", color: "btn-secondary" },
];

const PIPELINE_COLOR: Record<string, string> = {
  queued: "badge-gray", simplifying: "badge-blue", generating_pdfs: "badge-blue",
  sending: "badge-yellow", completed: "badge-green", error: "badge-red",
};

export default function DemoPage() {
  const [discharges, setDischarges]     = useState<Discharge[]>([]);
  const [selected, setSelected]         = useState<Discharge | null>(null);
  const [messages, setMessages]         = useState<WaMessage[]>([]);
  const [customMsg, setCustomMsg]       = useState("");
  const [busy, setBusy]                 = useState<string | null>(null);
  const [toast, setToast]               = useState<string | null>(null);
  const messagesEndRef                  = useRef<HTMLDivElement>(null);

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 3000);
  };

  const loadDischarges = async () => {
    const d = await getRecentDischarges(15).catch(() => []);
    setDischarges(d as Discharge[]);
  };

  const loadMessages = async (phone: string) => {
    const all = await getRecentMessages(40).catch(() => []) as WaMessage[];
    setMessages(all.filter((m) => m.phone_number === phone).reverse());
  };

  useEffect(() => {
    loadDischarges();
  }, []);

  useEffect(() => {
    if (!selected) return;
    loadMessages(selected.phone_number);

    const es = createEventSource();
    es.onmessage = (e) => {
      try {
        const ev = JSON.parse(e.data);
        if (["message", "discharge_sent", "feedback_requested"].includes(ev.type)) {
          loadMessages(selected.phone_number);
          loadDischarges();
        }
      } catch {}
    };
    return () => es.close();
  }, [selected]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const doAction = async (action: string, label: string) => {
    if (!selected) return;
    setBusy(action);
    try {
      await demoTrigger(selected.id, action);
      showToast(`✓ ${label} triggered`);
      setTimeout(() => loadDischarges(), 2000);
    } catch (e: unknown) {
      showToast(`✗ ${e instanceof Error ? e.message : "Failed"}`);
    } finally {
      setBusy(null);
    }
  };

  const sendReply = async (msg: string) => {
    if (!selected || !msg.trim()) return;
    setBusy("reply");
    try {
      await simulateReply(selected.phone_number, msg.trim());
      showToast("✓ Message sent to conversation engine");
      setCustomMsg("");
      setTimeout(() => loadMessages(selected.phone_number), 1200);
    } catch (e: unknown) {
      showToast(`✗ ${e instanceof Error ? e.message : "Failed"}`);
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="flex h-screen overflow-hidden">

      {/* ── Left: discharge list ── */}
      <div className="w-72 border-r border-slate-200 bg-white flex flex-col shrink-0">
        <div className="px-4 py-4 border-b border-slate-100">
          <h2 className="font-bold text-slate-800 text-sm">Demo Controller</h2>
          <p className="text-xs text-slate-500 mt-0.5">Select a discharge to simulate</p>
        </div>
        <div className="flex-1 overflow-y-auto">
          {discharges.length === 0 ? (
            <div className="text-center text-xs text-slate-400 py-12 px-4">
              No discharges yet.<br />Submit one via New Discharge.
            </div>
          ) : (
            discharges.map((d) => (
              <button
                key={d.id}
                onClick={() => setSelected(d)}
                className={`w-full text-left px-4 py-3 border-b border-slate-100 hover:bg-brand-50 transition-colors ${
                  selected?.id === d.id ? "bg-brand-50 border-l-2 border-l-brand-500" : ""
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <div className="text-sm font-semibold text-slate-800 truncate">{d.patient_name}</div>
                    <div className="text-xs text-slate-500 truncate mt-0.5">{d.primary_diagnosis}</div>
                    <div className="text-xs text-slate-400 mt-0.5">{d.phone_number}</div>
                  </div>
                  <span className={`badge ${PIPELINE_COLOR[d.pipeline_status] || "badge-gray"} shrink-0 mt-0.5`}>
                    {d.pipeline_status}
                  </span>
                </div>
                <div className="text-[10px] text-slate-400 mt-1">
                  {formatDistanceToNow(new Date(d.created_at), { addSuffix: true })}
                </div>
              </button>
            ))
          )}
        </div>
        <div className="p-3 border-t border-slate-100">
          <button onClick={loadDischarges} className="btn-secondary w-full text-xs py-1.5">
            Refresh List
          </button>
        </div>
      </div>

      {/* ── Middle: WhatsApp chat simulation ── */}
      <div className="flex-1 flex flex-col min-w-0 bg-[#eae6df]">
        {/* Chat header */}
        <div className="bg-[#075e54] text-white px-4 py-3 flex items-center gap-3">
          <div className="w-9 h-9 rounded-full bg-white/20 flex items-center justify-center font-bold text-sm">
            {selected ? selected.patient_name[0] : "?"}
          </div>
          <div>
            <div className="font-semibold text-sm">{selected?.patient_name || "Select a patient"}</div>
            <div className="text-xs text-white/70">{selected?.phone_number || "No patient selected"}</div>
          </div>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto px-4 py-4 space-y-2">
          {!selected ? (
            <div className="text-center text-slate-500 text-sm mt-16">
              ← Select a discharge to see the conversation
            </div>
          ) : messages.length === 0 ? (
            <div className="text-center text-slate-500 text-sm mt-16">
              No messages yet for this patient.
              <br />
              <span className="text-xs text-slate-400">Trigger "Re-send PDFs" to start the conversation.</span>
            </div>
          ) : (
            messages.map((m) => (
              <div
                key={m.id}
                className={`flex ${m.direction === "outbound" ? "justify-end" : "justify-start"}`}
              >
                <div className={`max-w-[75%] rounded-lg px-3 py-2 shadow-sm ${
                  m.direction === "outbound"
                    ? "bg-[#dcf8c6] text-slate-800"
                    : "bg-white text-slate-800"
                }`}>
                  {m.direction === "outbound" && (
                    <div className="text-[9px] text-[#075e54] font-semibold mb-0.5 uppercase tracking-wide">
                      Hospital
                    </div>
                  )}
                  <p className="text-sm whitespace-pre-wrap leading-relaxed">{m.content}</p>
                  <div className={`text-[10px] mt-1 text-right ${
                    m.direction === "outbound" ? "text-slate-500" : "text-slate-400"
                  }`}>
                    {format(new Date(m.sent_at), "hh:mm a")}
                    {m.direction === "outbound" && " ✓✓"}
                  </div>
                </div>
              </div>
            ))
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Message input */}
        {selected && (
          <div className="bg-[#f0f0f0] px-3 py-2 border-t border-slate-200">
            <div className="flex gap-2">
              <input
                className="flex-1 rounded-full px-4 py-2 text-sm border-0 focus:outline-none focus:ring-2 focus:ring-[#075e54] bg-white"
                placeholder="Type a patient reply to simulate…"
                value={customMsg}
                onChange={(e) => setCustomMsg(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && sendReply(customMsg)}
              />
              <button
                onClick={() => sendReply(customMsg)}
                disabled={!customMsg.trim() || busy === "reply"}
                className="w-10 h-10 rounded-full bg-[#075e54] text-white flex items-center justify-center disabled:opacity-50 hover:bg-[#128c7e] transition-colors"
              >
                {busy === "reply" ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />}
              </button>
            </div>
          </div>
        )}
      </div>

      {/* ── Right: action panel ── */}
      <div className="w-64 border-l border-slate-200 bg-white flex flex-col shrink-0 overflow-y-auto">
        <div className="px-4 py-4 border-b border-slate-100">
          <h2 className="font-bold text-slate-800 text-sm">Actions</h2>
          <p className="text-xs text-slate-500 mt-0.5">Trigger demo events</p>
        </div>

        {selected ? (
          <div className="p-4 space-y-4">
            {/* Pipeline actions */}
            <div>
              <div className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">
                Pipeline
              </div>
              <div className="space-y-2">
                <ActionBtn
                  icon={FileText} label="Re-send PDFs"
                  loading={busy === "resend_pdfs"}
                  onClick={() => doAction("resend_pdfs", "Re-send PDFs")}
                />
                <ActionBtn
                  icon={MessageSquare} label="Send Feedback Request"
                  loading={busy === "send_feedback"}
                  onClick={() => doAction("send_feedback", "Feedback Request")}
                />
                <ActionBtn
                  icon={CalendarX} label="Simulate No-Show"
                  loading={busy === "simulate_noshow"}
                  onClick={() => doAction("simulate_noshow", "No-Show")}
                  danger
                />
              </div>
            </div>

            {/* Quick replies */}
            <div>
              <div className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">
                Quick Patient Replies
              </div>
              <div className="space-y-1.5">
                {QUICK_REPLIES.map((r) => (
                  <button
                    key={r.label}
                    onClick={() => sendReply(r.message)}
                    disabled={busy === "reply"}
                    className={`w-full text-left text-xs px-3 py-2 rounded-lg border transition-colors
                      ${r.color === "btn-danger"
                        ? "bg-red-50 border-red-200 text-red-700 hover:bg-red-100"
                        : "bg-slate-50 border-slate-200 text-slate-700 hover:bg-brand-50 hover:border-brand-200"
                      } disabled:opacity-50`}
                  >
                    {r.label}
                  </button>
                ))}
              </div>
            </div>

            {/* Patient info */}
            <div className="bg-slate-50 rounded-lg p-3 text-xs space-y-1">
              <div className="font-semibold text-slate-600 mb-1.5">Selected Discharge</div>
              <div><span className="text-slate-400">Patient: </span>{selected.patient_name}</div>
              <div><span className="text-slate-400">Doctor: </span>{selected.doctor_name}</div>
              <div><span className="text-slate-400">Status: </span>
                <span className={`badge ${PIPELINE_COLOR[selected.pipeline_status] || "badge-gray"}`}>
                  {selected.pipeline_status}
                </span>
              </div>
              {selected.summary_pdf_url && (
                <a href={selected.summary_pdf_url} target="_blank" rel="noreferrer"
                  className="block text-brand-600 hover:underline pt-1">
                  View Summary PDF ↗
                </a>
              )}
              {selected.invoice_pdf_url && (
                <a href={selected.invoice_pdf_url} target="_blank" rel="noreferrer"
                  className="block text-brand-600 hover:underline">
                  View Invoice PDF ↗
                </a>
              )}
            </div>
          </div>
        ) : (
          <div className="p-4 text-center text-xs text-slate-400 mt-8">
            Select a discharge from the list to enable actions.
          </div>
        )}
      </div>

      {/* Toast */}
      {toast && (
        <div className="fixed bottom-6 left-1/2 -translate-x-1/2 bg-slate-800 text-white text-sm px-5 py-2.5 rounded-full shadow-lg z-50 animate-pulse">
          {toast}
        </div>
      )}
    </div>
  );
}

function ActionBtn({
  icon: Icon, label, onClick, loading, danger,
}: {
  icon: React.ElementType; label: string;
  onClick: () => void; loading?: boolean; danger?: boolean;
}) {
  return (
    <button
      onClick={onClick}
      disabled={loading}
      className={`w-full flex items-center gap-2 px-3 py-2 rounded-lg border text-xs font-medium transition-colors disabled:opacity-50
        ${danger
          ? "bg-red-50 border-red-200 text-red-700 hover:bg-red-100"
          : "bg-white border-slate-200 text-slate-700 hover:bg-brand-50 hover:border-brand-300"
        }`}
    >
      {loading ? <Loader2 size={13} className="animate-spin" /> : <Icon size={13} />}
      {label}
    </button>
  );
}
