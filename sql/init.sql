-- ─────────────────────────────────────────────────────────────
-- Patient Engagement System — Database Initialisation
-- ─────────────────────────────────────────────────────────────

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
-- Apache AGE extension skipped (using postgres:16-alpine for demo)
-- CREATE EXTENSION IF NOT EXISTS age;

-- ── Core tables ──────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS phone_numbers (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    number          VARCHAR(20) UNIQUE NOT NULL,
    whatsapp_opt_in BOOLEAN DEFAULT FALSE,
    opt_in_at       TIMESTAMPTZ,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS family_cards (
    id               UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    card_number      VARCHAR(30) UNIQUE,
    primary_phone_id UUID REFERENCES phone_numbers(id),
    created_at       TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS doctors (
    id         UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name       VARCHAR(200) NOT NULL,
    specialty  VARCHAR(100),
    department VARCHAR(100),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS patients (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    registration_number VARCHAR(30) UNIQUE,
    name                VARCHAR(200) NOT NULL,
    dob                 DATE,
    gender              VARCHAR(10),
    age                 INTEGER,
    address             TEXT,
    phone_id            UUID REFERENCES phone_numbers(id),
    family_card_id      UUID REFERENCES family_cards(id),
    language_preference VARCHAR(5) DEFAULT 'en',
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS appointments (
    id               UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id       UUID REFERENCES patients(id) ON DELETE CASCADE,
    doctor_id        UUID REFERENCES doctors(id),
    scheduled_at     TIMESTAMPTZ NOT NULL,
    appointment_type VARCHAR(50) DEFAULT 'review',
    status           VARCHAR(30) DEFAULT 'upcoming',
    notes            TEXT,
    created_at       TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS discharge_events (
    id                    UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id            UUID REFERENCES patients(id) ON DELETE CASCADE,
    doctor_id             UUID REFERENCES doctors(id),
    admission_date        DATE,
    discharge_date        DATE DEFAULT CURRENT_DATE,
    primary_diagnosis     TEXT NOT NULL,
    icd_code              VARCHAR(20),
    secondary_diagnoses   TEXT,
    procedures_performed  TEXT,
    discharge_condition   VARCHAR(30) DEFAULT 'stable',
    instructions          TEXT,
    warning_signs         TEXT,
    activity_restrictions TEXT,
    dietary_instructions  TEXT,
    simplified_en         TEXT,
    simplified_hi         TEXT,
    simplified_te         TEXT,
    summary_pdf_url       TEXT,
    invoice_pdf_url       TEXT,
    pipeline_status       VARCHAR(30) DEFAULT 'pending',
    created_at            TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS medications_prescribed (
    id           UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    discharge_id UUID REFERENCES discharge_events(id) ON DELETE CASCADE,
    drug_name    VARCHAR(200) NOT NULL,
    dose         VARCHAR(100),
    frequency    VARCHAR(100),
    duration_days INTEGER,
    instructions TEXT,
    created_at   TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS invoices (
    id             UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    discharge_id   UUID REFERENCES discharge_events(id) ON DELETE CASCADE,
    invoice_number VARCHAR(30) UNIQUE,
    total_amount   NUMERIC(12,2) DEFAULT 0,
    paid_amount    NUMERIC(12,2) DEFAULT 0,
    balance        NUMERIC(12,2) DEFAULT 0,
    payment_status VARCHAR(30) DEFAULT 'pending',
    pdf_url        TEXT,
    created_at     TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS invoice_items (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    invoice_id  UUID REFERENCES invoices(id) ON DELETE CASCADE,
    description VARCHAR(300),
    quantity    INTEGER DEFAULT 1,
    rate        NUMERIC(10,2) DEFAULT 0,
    amount      NUMERIC(10,2) DEFAULT 0
);

CREATE TABLE IF NOT EXISTS whatsapp_messages (
    id             UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    phone_number   VARCHAR(20) NOT NULL,
    patient_id     UUID REFERENCES patients(id),
    direction      VARCHAR(10) NOT NULL,
    content        TEXT,
    message_type   VARCHAR(30) DEFAULT 'text',
    wa_message_sid VARCHAR(100),
    status         VARCHAR(30) DEFAULT 'sent',
    sent_at        TIMESTAMPTZ DEFAULT NOW(),
    created_at     TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS conversation_sessions (
    id                UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    phone_number      VARCHAR(20) UNIQUE NOT NULL,
    active_patient_id UUID REFERENCES patients(id),
    state             VARCHAR(50) DEFAULT 'IDLE',
    context           JSONB DEFAULT '{}',
    last_active_at    TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS feedback_responses (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id    UUID REFERENCES patients(id),
    discharge_id  UUID REFERENCES discharge_events(id),
    trigger_type  VARCHAR(50) DEFAULT 'post_discharge',
    rating        INTEGER CHECK (rating >= 1 AND rating <= 4),
    sentiment_label VARCHAR(20),
    raw_text      TEXT,
    created_at    TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS complaints (
    id                UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id        UUID REFERENCES patients(id),
    category          VARCHAR(50) DEFAULT 'general',
    urgency_flag      BOOLEAN DEFAULT FALSE,
    status            VARCHAR(30) DEFAULT 'open',
    raw_text          TEXT,
    summary_text      TEXT,
    source_message_id UUID REFERENCES whatsapp_messages(id),
    created_at        TIMESTAMPTZ DEFAULT NOW(),
    resolved_at       TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS reminder_logs (
    id               UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id       UUID REFERENCES patients(id),
    appointment_id   UUID REFERENCES appointments(id),
    reminder_type    VARCHAR(50),
    sent_at          TIMESTAMPTZ DEFAULT NOW(),
    outcome          VARCHAR(30) DEFAULT 'pending'
);

-- ── Indexes ───────────────────────────────────────────────────

CREATE INDEX IF NOT EXISTS idx_patients_phone     ON patients(phone_id);
CREATE INDEX IF NOT EXISTS idx_patients_family    ON patients(family_card_id);
CREATE INDEX IF NOT EXISTS idx_appointments_status ON appointments(status);
CREATE INDEX IF NOT EXISTS idx_appointments_sched  ON appointments(scheduled_at);
CREATE INDEX IF NOT EXISTS idx_messages_phone      ON whatsapp_messages(phone_number);
CREATE INDEX IF NOT EXISTS idx_messages_direction  ON whatsapp_messages(direction);
CREATE INDEX IF NOT EXISTS idx_discharge_patient   ON discharge_events(patient_id);
CREATE INDEX IF NOT EXISTS idx_complaints_status   ON complaints(status);

-- ── Seed demo doctors ─────────────────────────────────────────

INSERT INTO doctors (id, name, specialty, department) VALUES
    ('a0000000-0000-0000-0000-000000000001', 'Dr. Anand Kumar',   'Endocrinology',    'Medicine'),
    ('a0000000-0000-0000-0000-000000000002', 'Dr. Priya Sharma',  'Cardiology',       'Cardiology'),
    ('a0000000-0000-0000-0000-000000000003', 'Dr. Ravi Reddy',    'Orthopaedics',     'Surgery'),
    ('a0000000-0000-0000-0000-000000000004', 'Dr. Sunita Rao',    'General Medicine', 'Medicine'),
    ('a0000000-0000-0000-0000-000000000005', 'Dr. Kiran Babu',    'Neurology',        'Medicine')
ON CONFLICT (id) DO NOTHING;

-- ── Apache AGE Graph setup skipped for demo ──────────────────
-- Graph queries fall back gracefully when AGE is unavailable.
-- To enable: use apache/age image and uncomment extension above.

-- (AGE label creation removed — using postgres:16-alpine for demo)
