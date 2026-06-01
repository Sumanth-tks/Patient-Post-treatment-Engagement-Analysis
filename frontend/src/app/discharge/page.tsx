"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Plus, Trash2, CheckCircle, Loader2, AlertCircle } from "lucide-react";
import { getDoctors, submitDischarge } from "@/lib/api";
import type { Doctor } from "@/types";

interface MedRow { drug_name: string; dose: string; frequency: string; duration_days: string; instructions: string; }
interface ItemRow { description: string; quantity: string; rate: string; amount: string; }

const EMPTY_MED: MedRow = { drug_name: "", dose: "", frequency: "", duration_days: "", instructions: "" };
const EMPTY_ITEM: ItemRow = { description: "", quantity: "1", rate: "", amount: "" };

const LANGS = [
  { value: "en", label: "English" },
  { value: "hi", label: "हिंदी (Hindi)" },
  { value: "te", label: "తెలుగు (Telugu)" },
  { value: "ur", label: "اردو (Urdu)" },
];

const CONDITIONS = ["stable", "guarded", "critical"];
const APPT_TYPES = ["review", "opd", "lab", "procedure"];

export default function DischargePage() {
  const router = useRouter();
  const [doctors, setDoctors] = useState<Doctor[]>([]);
  const [meds, setMeds] = useState<MedRow[]>([{ ...EMPTY_MED }]);
  const [items, setItems] = useState<ItemRow[]>([{ ...EMPTY_ITEM }]);
  const [status, setStatus] = useState<"idle" | "loading" | "success" | "error">("idle");
  const [errorMsg, setErrorMsg] = useState("");
  const [dischargeId, setDischargeId] = useState("");

  const [form, setForm] = useState({
    // Patient
    patient_name: "", dob: "", age: "", gender: "Female",
    phone: "", address: "", language_preference: "en", family_card_id: "",
    // Clinical
    admission_date: "", discharge_date: new Date().toISOString().slice(0, 10),
    primary_diagnosis: "", icd_code: "", secondary_diagnoses: "",
    procedures_performed: "", discharge_condition: "stable",
    doctor_id: "", instructions: "", warning_signs: "",
    activity_restrictions: "", dietary_instructions: "",
    // Appointment
    appt_doctor_id: "", appt_scheduled_at: "", appt_type: "review",
    // Invoice
    paid_amount: "0", payment_status: "pending",
  });

  useEffect(() => {
    getDoctors().then(setDoctors).catch(() => {});
  }, []);

  const set = (k: string, v: string) => setForm((f) => ({ ...f, [k]: v }));

  // Auto-calculate invoice totals
  const totalAmount = items.reduce((s, i) => s + (parseFloat(i.amount) || 0), 0);
  const balance = totalAmount - (parseFloat(form.paid_amount) || 0);

  const updateItem = (idx: number, key: keyof ItemRow, val: string) => {
    setItems((prev) => {
      const next = [...prev];
      next[idx] = { ...next[idx], [key]: val };
      if (key === "quantity" || key === "rate") {
        const qty = parseFloat(key === "quantity" ? val : next[idx].quantity) || 0;
        const rate = parseFloat(key === "rate" ? val : next[idx].rate) || 0;
        next[idx].amount = (qty * rate).toFixed(2);
      }
      return next;
    });
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.patient_name || !form.phone || !form.primary_diagnosis || !form.doctor_id) {
      setErrorMsg("Please fill in all required fields (name, phone, diagnosis, treating doctor).");
      return;
    }
    if (!form.appt_doctor_id || !form.appt_scheduled_at) {
      setErrorMsg("Please complete the follow-up appointment details.");
      return;
    }

    setStatus("loading");
    setErrorMsg("");

    try {
      const payload = {
        patient: {
          name: form.patient_name,
          dob: form.dob || null,
          age: form.age ? parseInt(form.age) : null,
          gender: form.gender,
          phone: form.phone,
          address: form.address,
          language_preference: form.language_preference,
          family_card_id: form.family_card_id || null,
        },
        admission_date: form.admission_date || null,
        discharge_date: form.discharge_date,
        primary_diagnosis: form.primary_diagnosis,
        icd_code: form.icd_code || null,
        secondary_diagnoses: form.secondary_diagnoses || null,
        procedures_performed: form.procedures_performed || null,
        discharge_condition: form.discharge_condition,
        instructions: form.instructions,
        warning_signs: form.warning_signs || null,
        activity_restrictions: form.activity_restrictions || null,
        dietary_instructions: form.dietary_instructions || null,
        medications: meds
          .filter((m) => m.drug_name.trim())
          .map((m) => ({
            drug_name: m.drug_name,
            dose: m.dose,
            frequency: m.frequency,
            duration_days: m.duration_days ? parseInt(m.duration_days) : null,
            instructions: m.instructions || null,
          })),
        appointment: {
          doctor_id: form.appt_doctor_id,
          scheduled_at: new Date(form.appt_scheduled_at).toISOString(),
          appointment_type: form.appt_type,
        },
        invoice: {
          items: items
            .filter((i) => i.description.trim())
            .map((i) => ({
              description: i.description,
              quantity: parseInt(i.quantity) || 1,
              rate: parseFloat(i.rate) || 0,
              amount: parseFloat(i.amount) || 0,
            })),
          total_amount: totalAmount,
          paid_amount: parseFloat(form.paid_amount) || 0,
          balance: balance,
          payment_status: form.payment_status,
        },
      };

      const res = await submitDischarge(payload);
      setDischargeId(res.discharge_id);
      setStatus("success");
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Submission failed.");
      setStatus("error");
    }
  };

  if (status === "success") {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="card max-w-md w-full text-center space-y-4">
          <div className="flex justify-center">
            <CheckCircle size={56} className="text-emerald-500" />
          </div>
          <h2 className="text-xl font-bold text-slate-800">Discharge Submitted!</h2>
          <p className="text-sm text-slate-600">
            The pipeline is running. PDFs are being generated and will be sent via WhatsApp.
          </p>
          <p className="text-xs text-slate-400 font-mono bg-slate-50 rounded px-3 py-2">
            ID: {dischargeId}
          </p>
          <div className="flex gap-3 justify-center">
            <button onClick={() => router.push("/")} className="btn-secondary">
              View Dashboard
            </button>
            <button onClick={() => router.push("/demo")} className="btn-primary">
              Open Demo Controller
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 max-w-5xl mx-auto">
      <div className="mb-6">
        <h1 className="text-xl font-bold text-slate-800">New Discharge</h1>
        <p className="text-sm text-slate-500 mt-0.5">
          Fill in patient details to generate discharge PDFs and send via WhatsApp.
        </p>
      </div>

      {errorMsg && (
        <div className="mb-4 flex items-start gap-2 bg-red-50 border border-red-200 rounded-lg p-3">
          <AlertCircle size={16} className="text-red-500 mt-0.5 shrink-0" />
          <p className="text-sm text-red-700">{errorMsg}</p>
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-5">

        {/* ── Patient information ── */}
        <div className="card">
          <h2 className="section-title">Patient Information</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            <div className="md:col-span-2">
              <label className="label">Full Name *</label>
              <input className="input" placeholder="e.g. Lakshmi Devi" value={form.patient_name}
                onChange={(e) => set("patient_name", e.target.value)} required />
            </div>
            <div>
              <label className="label">Date of Birth</label>
              <input type="date" className="input" value={form.dob}
                onChange={(e) => set("dob", e.target.value)} />
            </div>
            <div>
              <label className="label">Age</label>
              <input type="number" className="input" placeholder="52" value={form.age}
                onChange={(e) => set("age", e.target.value)} min={0} max={120} />
            </div>
            <div>
              <label className="label">Gender</label>
              <select className="input" value={form.gender} onChange={(e) => set("gender", e.target.value)}>
                <option>Female</option><option>Male</option><option>Other</option>
              </select>
            </div>
            <div>
              <label className="label">WhatsApp Number *</label>
              <input className="input" placeholder="+91 98765 43210" value={form.phone}
                onChange={(e) => set("phone", e.target.value)} required />
            </div>
            <div>
              <label className="label">Preferred Language</label>
              <select className="input" value={form.language_preference}
                onChange={(e) => set("language_preference", e.target.value)}>
                {LANGS.map((l) => <option key={l.value} value={l.value}>{l.label}</option>)}
              </select>
            </div>
            <div>
              <label className="label">Family Card ID <span className="font-normal normal-case text-slate-400">(optional)</span></label>
              <input className="input" placeholder="Leave blank to auto-create" value={form.family_card_id}
                onChange={(e) => set("family_card_id", e.target.value)} />
            </div>
            <div className="md:col-span-2">
              <label className="label">Address</label>
              <input className="input" placeholder="Patient address" value={form.address}
                onChange={(e) => set("address", e.target.value)} />
            </div>
          </div>
        </div>

        {/* ── Clinical summary ── */}
        <div className="card">
          <h2 className="section-title">Clinical Summary</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            <div>
              <label className="label">Admission Date</label>
              <input type="date" className="input" value={form.admission_date}
                onChange={(e) => set("admission_date", e.target.value)} />
            </div>
            <div>
              <label className="label">Discharge Date</label>
              <input type="date" className="input" value={form.discharge_date}
                onChange={(e) => set("discharge_date", e.target.value)} />
            </div>
            <div>
              <label className="label">Discharge Condition</label>
              <select className="input" value={form.discharge_condition}
                onChange={(e) => set("discharge_condition", e.target.value)}>
                {CONDITIONS.map((c) => <option key={c}>{c}</option>)}
              </select>
            </div>
            <div className="lg:col-span-2">
              <label className="label">Primary Diagnosis *</label>
              <input className="input" placeholder="e.g. Type 2 Diabetes with peripheral neuropathy"
                value={form.primary_diagnosis} onChange={(e) => set("primary_diagnosis", e.target.value)} required />
            </div>
            <div>
              <label className="label">ICD-10 Code</label>
              <input className="input" placeholder="e.g. E11.40" value={form.icd_code}
                onChange={(e) => set("icd_code", e.target.value)} />
            </div>
            <div>
              <label className="label">Treating Doctor *</label>
              <select className="input" value={form.doctor_id}
                onChange={(e) => set("doctor_id", e.target.value)} required>
                <option value="">Select doctor</option>
                {doctors.map((d) => (
                  <option key={d.id} value={d.id}>{d.name} — {d.department}</option>
                ))}
              </select>
            </div>
            <div className="md:col-span-2">
              <label className="label">Secondary Diagnoses</label>
              <input className="input" placeholder="Comma separated if multiple" value={form.secondary_diagnoses}
                onChange={(e) => set("secondary_diagnoses", e.target.value)} />
            </div>
            <div className="lg:col-span-3">
              <label className="label">Procedures Performed</label>
              <input className="input" placeholder="e.g. ECG, Blood glucose monitoring" value={form.procedures_performed}
                onChange={(e) => set("procedures_performed", e.target.value)} />
            </div>
            <div className="lg:col-span-3">
              <label className="label">Discharge Instructions *</label>
              <textarea className="input h-24 resize-none" placeholder="Write detailed post-discharge instructions for the patient…"
                value={form.instructions} onChange={(e) => set("instructions", e.target.value)} required />
            </div>
            <div>
              <label className="label">Warning Signs</label>
              <textarea className="input h-20 resize-none" placeholder="Symptoms that require immediate hospital visit…"
                value={form.warning_signs} onChange={(e) => set("warning_signs", e.target.value)} />
            </div>
            <div>
              <label className="label">Activity Restrictions</label>
              <textarea className="input h-20 resize-none" placeholder="Rest, avoid stairs, no heavy lifting…"
                value={form.activity_restrictions} onChange={(e) => set("activity_restrictions", e.target.value)} />
            </div>
            <div>
              <label className="label">Dietary Instructions</label>
              <textarea className="input h-20 resize-none" placeholder="Low sugar diet, avoid fried food…"
                value={form.dietary_instructions} onChange={(e) => set("dietary_instructions", e.target.value)} />
            </div>
          </div>
        </div>

        {/* ── Medications ── */}
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h2 className="section-title mb-0 border-0 pb-0">Medications Prescribed</h2>
            <button type="button" onClick={() => setMeds((m) => [...m, { ...EMPTY_MED }])}
              className="btn-secondary flex items-center gap-1.5 py-1.5 text-xs">
              <Plus size={13} /> Add Row
            </button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs text-slate-500 border-b border-slate-200">
                  <th className="pb-2 font-semibold pr-3">Medicine Name *</th>
                  <th className="pb-2 font-semibold pr-3">Dose</th>
                  <th className="pb-2 font-semibold pr-3">Frequency</th>
                  <th className="pb-2 font-semibold pr-3">Days</th>
                  <th className="pb-2 font-semibold pr-3">Instructions</th>
                  <th className="pb-2 w-8"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-50">
                {meds.map((m, i) => (
                  <tr key={i}>
                    <td className="py-1.5 pr-3">
                      <input className="input text-xs" placeholder="Metformin" value={m.drug_name}
                        onChange={(e) => setMeds((prev) => { const n=[...prev]; n[i].drug_name=e.target.value; return n; })} />
                    </td>
                    <td className="py-1.5 pr-3">
                      <input className="input text-xs" placeholder="500mg" value={m.dose}
                        onChange={(e) => setMeds((prev) => { const n=[...prev]; n[i].dose=e.target.value; return n; })} />
                    </td>
                    <td className="py-1.5 pr-3">
                      <input className="input text-xs" placeholder="Twice daily" value={m.frequency}
                        onChange={(e) => setMeds((prev) => { const n=[...prev]; n[i].frequency=e.target.value; return n; })} />
                    </td>
                    <td className="py-1.5 pr-3">
                      <input type="number" className="input text-xs w-16" placeholder="30" value={m.duration_days}
                        onChange={(e) => setMeds((prev) => { const n=[...prev]; n[i].duration_days=e.target.value; return n; })} />
                    </td>
                    <td className="py-1.5 pr-3">
                      <input className="input text-xs" placeholder="After food" value={m.instructions}
                        onChange={(e) => setMeds((prev) => { const n=[...prev]; n[i].instructions=e.target.value; return n; })} />
                    </td>
                    <td className="py-1.5">
                      {meds.length > 1 && (
                        <button type="button" onClick={() => setMeds((p) => p.filter((_, j) => j !== i))}
                          className="text-red-400 hover:text-red-600 p-1">
                          <Trash2 size={14} />
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* ── Follow-up appointment ── */}
        <div className="card">
          <h2 className="section-title">Follow-up Appointment</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="label">Doctor *</label>
              <select className="input" value={form.appt_doctor_id}
                onChange={(e) => set("appt_doctor_id", e.target.value)} required>
                <option value="">Select doctor</option>
                {doctors.map((d) => (
                  <option key={d.id} value={d.id}>{d.name} — {d.department}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">Date & Time *</label>
              <input type="datetime-local" className="input" value={form.appt_scheduled_at}
                onChange={(e) => set("appt_scheduled_at", e.target.value)} required />
            </div>
            <div>
              <label className="label">Appointment Type</label>
              <select className="input" value={form.appt_type} onChange={(e) => set("appt_type", e.target.value)}>
                {APPT_TYPES.map((t) => <option key={t}>{t}</option>)}
              </select>
            </div>
          </div>
        </div>

        {/* ── Invoice ── */}
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h2 className="section-title mb-0 border-0 pb-0">Invoice</h2>
            <button type="button" onClick={() => setItems((i) => [...i, { ...EMPTY_ITEM }])}
              className="btn-secondary flex items-center gap-1.5 py-1.5 text-xs">
              <Plus size={13} /> Add Item
            </button>
          </div>
          <div className="overflow-x-auto mb-4">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs text-slate-500 border-b border-slate-200">
                  <th className="pb-2 font-semibold pr-3 w-1/2">Description *</th>
                  <th className="pb-2 font-semibold pr-3">Qty</th>
                  <th className="pb-2 font-semibold pr-3">Rate (₹)</th>
                  <th className="pb-2 font-semibold pr-3">Amount (₹)</th>
                  <th className="pb-2 w-8"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-50">
                {items.map((it, i) => (
                  <tr key={i}>
                    <td className="py-1.5 pr-3">
                      <input className="input text-xs" placeholder="Consultation fee" value={it.description}
                        onChange={(e) => updateItem(i, "description", e.target.value)} />
                    </td>
                    <td className="py-1.5 pr-3">
                      <input type="number" className="input text-xs w-16" value={it.quantity}
                        onChange={(e) => updateItem(i, "quantity", e.target.value)} min="1" />
                    </td>
                    <td className="py-1.5 pr-3">
                      <input type="number" className="input text-xs" placeholder="0.00" value={it.rate}
                        onChange={(e) => updateItem(i, "rate", e.target.value)} step="0.01" />
                    </td>
                    <td className="py-1.5 pr-3">
                      <input type="number" className="input text-xs" value={it.amount}
                        onChange={(e) => updateItem(i, "amount", e.target.value)} step="0.01" readOnly />
                    </td>
                    <td className="py-1.5">
                      {items.length > 1 && (
                        <button type="button" onClick={() => setItems((p) => p.filter((_, j) => j !== i))}
                          className="text-red-400 hover:text-red-600 p-1">
                          <Trash2 size={14} />
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="flex flex-col md:flex-row gap-4 items-start justify-between">
            <div className="grid grid-cols-2 gap-4 flex-1">
              <div>
                <label className="label">Amount Paid (₹)</label>
                <input type="number" className="input" placeholder="0" value={form.paid_amount}
                  onChange={(e) => set("paid_amount", e.target.value)} step="0.01" />
              </div>
              <div>
                <label className="label">Payment Status</label>
                <select className="input" value={form.payment_status}
                  onChange={(e) => set("payment_status", e.target.value)}>
                  <option value="pending">Pending</option>
                  <option value="paid">Paid</option>
                  <option value="partial">Partial</option>
                </select>
              </div>
            </div>
            <div className="bg-slate-50 rounded-lg p-4 min-w-48 text-right space-y-1.5">
              <div className="text-xs text-slate-500">Total: <strong className="text-slate-800">₹{totalAmount.toFixed(2)}</strong></div>
              <div className="text-xs text-emerald-600">Paid: <strong>₹{(parseFloat(form.paid_amount)||0).toFixed(2)}</strong></div>
              <div className={`text-sm font-bold ${balance > 0 ? "text-red-600" : "text-emerald-600"}`}>
                Balance: ₹{balance.toFixed(2)}
              </div>
            </div>
          </div>
        </div>

        {/* Submit */}
        <div className="flex justify-end gap-3 pb-8">
          <button type="button" onClick={() => router.push("/")} className="btn-secondary">
            Cancel
          </button>
          <button type="submit" disabled={status === "loading"} className="btn-primary flex items-center gap-2">
            {status === "loading" ? (
              <><Loader2 size={16} className="animate-spin" /> Processing…</>
            ) : (
              "Submit Discharge & Send WhatsApp"
            )}
          </button>
        </div>
      </form>
    </div>
  );
}
