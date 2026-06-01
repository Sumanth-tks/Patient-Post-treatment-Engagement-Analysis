export interface Doctor {
  id: string;
  name: string;
  specialty: string;
  department: string;
}

export interface Patient {
  id: string;
  registration_number: string;
  name: string;
  age?: number;
  gender?: string;
  language_preference: string;
  phone_number: string;
  family_card?: string;
}

export interface Medication {
  drug_name: string;
  dose: string;
  frequency: string;
  duration_days?: number;
  instructions?: string;
}

export interface InvoiceItem {
  description: string;
  quantity: number;
  rate: number;
  amount: number;
}

export interface Discharge {
  id: string;
  patient_name: string;
  phone_number: string;
  doctor_name: string;
  primary_diagnosis: string;
  discharge_date: string;
  pipeline_status: "queued" | "simplifying" | "generating_pdfs" | "sending" | "completed" | "error";
  summary_pdf_url?: string;
  invoice_pdf_url?: string;
  created_at: string;
}

export interface Appointment {
  id: string;
  patient_name: string;
  doctor_name: string;
  department: string;
  scheduled_at: string;
  status: string;
  appointment_type: string;
}

export interface WaMessage {
  id: string;
  phone_number: string;
  patient_name?: string;
  direction: "inbound" | "outbound";
  content: string;
  message_type: string;
  status: string;
  sent_at: string;
}

export interface Complaint {
  id: string;
  patient_name: string;
  phone_number: string;
  category: string;
  urgency_flag: boolean;
  status: string;
  raw_text: string;
  created_at: string;
}

export interface DashboardStats {
  total_patients: number;
  discharges_today: number;
  open_complaints: number;
  upcoming_appointments: number;
  messages_today: number;
  noshows_today: number;
}

export interface LiveEvent {
  type: string;
  payload: Record<string, unknown>;
  ts: string;
}
