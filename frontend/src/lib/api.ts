// Use relative URLs — Next.js proxy rewrites /api/* → internal api:8000
// Works in both Docker and local dev without any environment variable
const BASE = "";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...options?.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(`${res.status}: ${err}`);
  }
  return res.json();
}

// ── Patients ──────────────────────────────────────────────────
export const getPatients = () => request<unknown[]>("/api/patients");
export const createPatient = (data: unknown) =>
  request<{ id: string; registration_number: string }>("/api/patients", {
    method: "POST",
    body: JSON.stringify(data),
  });

// ── Doctors ───────────────────────────────────────────────────
export const getDoctors = () =>
  request<{ id: string; name: string; specialty: string; department: string }[]>(
    "/api/appointments/doctors"
  );

// ── Discharge ─────────────────────────────────────────────────
export const submitDischarge = (data: unknown) =>
  request<{ discharge_id: string; patient_id: string; status: string }>(
    "/api/discharge",
    { method: "POST", body: JSON.stringify(data) }
  );

export const getDischarges = (limit = 20) =>
  request<unknown[]>(`/api/discharge?limit=${limit}`);

export const getDischarge = (id: string) =>
  request<unknown>(`/api/discharge/${id}`);

// ── Appointments ──────────────────────────────────────────────
export const getAppointments = (status?: string) =>
  request<unknown[]>(`/api/appointments${status ? `?status=${status}` : ""}`);

export const updateAppointmentStatus = (id: string, status: string) =>
  request<unknown>(`/api/appointments/${id}/status?status=${status}`, {
    method: "PATCH",
  });

// ── Dashboard ─────────────────────────────────────────────────
export const getDashboardStats = () =>
  request<unknown>("/api/dashboard/stats");

export const getRecentMessages = (limit = 30) =>
  request<unknown[]>(`/api/dashboard/messages?limit=${limit}`);

export const getComplaints = (status = "open") =>
  request<unknown[]>(`/api/dashboard/complaints?status=${status}`);

export const getRecentDischarges = (limit = 10) =>
  request<unknown[]>(`/api/dashboard/discharges?limit=${limit}`);

// ── Demo ──────────────────────────────────────────────────────
export const simulateReply = (phone_number: string, message: string) =>
  request<unknown>("/api/demo/simulate-reply", {
    method: "POST",
    body: JSON.stringify({ phone_number, message }),
  });

export const demoTrigger = (discharge_id: string, action: string) =>
  request<unknown>("/api/demo/trigger", {
    method: "POST",
    body: JSON.stringify({ discharge_id, action }),
  });

// ── Analytics ─────────────────────────────────────────────────
export const getAnalyticsOverview      = ()             => request<unknown>("/api/analytics/overview");
export const getAppointmentOutcomes    = (days = 30)    => request<unknown[]>(`/api/analytics/appointment-outcomes?days=${days}`);
export const getRiskDistribution       = ()             => request<unknown[]>("/api/analytics/risk-distribution");
export const getComplaintCategories    = ()             => request<unknown[]>("/api/analytics/complaint-categories");
export const getFeedbackRatings        = ()             => request<unknown[]>("/api/analytics/feedback-ratings");
export const getMessageVolume          = (days = 14)    => request<unknown[]>(`/api/analytics/message-volume?days=${days}`);
export const getLanguageDistribution   = ()             => request<unknown[]>("/api/analytics/language-distribution");
export const getPipelineStatus         = ()             => request<unknown[]>("/api/analytics/pipeline-status");
export const getPatientRiskTable       = ()             => request<unknown[]>("/api/analytics/patient-risk-table");

// ── SSE stream ────────────────────────────────────────────────
export const createEventSource = () =>
  new EventSource(`${BASE}/api/dashboard/stream`);
