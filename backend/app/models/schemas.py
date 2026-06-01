from pydantic import BaseModel, Field
from typing import Optional
from datetime import date, datetime
from enum import Enum


class LanguageCode(str, Enum):
    en = "en"
    hi = "hi"
    te = "te"
    ur = "ur"


class DischargeCondition(str, Enum):
    stable = "stable"
    guarded = "guarded"
    critical = "critical"


class AppointmentType(str, Enum):
    review = "review"
    opd = "opd"
    lab = "lab"
    procedure = "procedure"


# ── Patient ───────────────────────────────────────────────────

class PatientCreate(BaseModel):
    name: str
    dob: Optional[date] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    phone: str
    address: Optional[str] = None
    language_preference: LanguageCode = LanguageCode.en
    family_card_id: Optional[str] = None


class PatientOut(BaseModel):
    id: str
    registration_number: Optional[str]
    name: str
    dob: Optional[date]
    age: Optional[int]
    gender: Optional[str]
    language_preference: str
    phone_number: Optional[str]
    family_card_id: Optional[str]
    created_at: datetime


# ── Medication ────────────────────────────────────────────────

class MedicationIn(BaseModel):
    drug_name: str
    dose: str
    frequency: str
    duration_days: Optional[int] = None
    instructions: Optional[str] = None


# ── Invoice item ──────────────────────────────────────────────

class InvoiceItemIn(BaseModel):
    description: str
    quantity: int = 1
    rate: float
    amount: float


# ── Invoice ───────────────────────────────────────────────────

class InvoiceIn(BaseModel):
    items: list[InvoiceItemIn]
    total_amount: float
    paid_amount: float = 0.0
    balance: float
    payment_status: str = "pending"


# ── Appointment ───────────────────────────────────────────────

class AppointmentIn(BaseModel):
    doctor_id: str
    scheduled_at: datetime
    appointment_type: AppointmentType = AppointmentType.review
    notes: Optional[str] = None


class AppointmentOut(BaseModel):
    id: str
    patient_id: str
    doctor_id: str
    doctor_name: Optional[str]
    department: Optional[str]
    scheduled_at: datetime
    appointment_type: str
    status: str
    created_at: datetime


# ── Discharge ─────────────────────────────────────────────────

class DischargeCreate(BaseModel):
    # Patient (create new or use existing)
    patient_id: Optional[str] = None
    patient: Optional[PatientCreate] = None

    # Clinical
    admission_date: Optional[date] = None
    discharge_date: date = Field(default_factory=date.today)
    primary_diagnosis: str
    icd_code: Optional[str] = None
    secondary_diagnoses: Optional[str] = None
    procedures_performed: Optional[str] = None
    discharge_condition: DischargeCondition = DischargeCondition.stable
    instructions: str
    warning_signs: Optional[str] = None
    activity_restrictions: Optional[str] = None
    dietary_instructions: Optional[str] = None
    medications: list[MedicationIn] = []

    # Appointment
    appointment: AppointmentIn

    # Invoice
    invoice: InvoiceIn


class DischargeOut(BaseModel):
    id: str
    patient_id: str
    patient_name: str
    phone_number: Optional[str]
    primary_diagnosis: str
    discharge_date: date
    pipeline_status: str
    summary_pdf_url: Optional[str]
    invoice_pdf_url: Optional[str]
    created_at: datetime


# ── Webhook ───────────────────────────────────────────────────

class TwilioWebhookPayload(BaseModel):
    From: str = ""
    To: str = ""
    Body: str = ""
    MessageSid: str = ""
    NumMedia: str = "0"
    MediaUrl0: Optional[str] = None
    ProfileName: Optional[str] = None


# ── Dashboard ─────────────────────────────────────────────────

class DashboardStats(BaseModel):
    total_patients: int
    discharges_today: int
    open_complaints: int
    upcoming_appointments: int
    messages_today: int


class MessageOut(BaseModel):
    id: str
    phone_number: str
    patient_name: Optional[str]
    direction: str
    content: Optional[str]
    message_type: str
    status: str
    sent_at: datetime


# ── Demo controller ───────────────────────────────────────────

class SimulateReply(BaseModel):
    phone_number: str
    message: str


class DemoTrigger(BaseModel):
    discharge_id: str
    action: str
