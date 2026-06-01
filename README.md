# PatientConnect — WhatsApp Patient Engagement System

> A full-stack, AI-powered patient engagement platform built for Indian hospitals.
> Delivers discharge summaries and invoices via WhatsApp, manages follow-up reminders,
> collects feedback, handles complaints, and predicts no-show risk using XGBoost ML.

---

## Objective

Indian hospitals face three persistent problems after patient discharge:

1. **Lost in translation** — Clinical discharge notes are written for doctors, not patients. Patients leave without understanding their diagnosis, medications, or follow-up instructions.
2. **No-show epidemic** — 30–50% of scheduled follow-up appointments are missed, leading to readmissions, revenue loss, and poorer outcomes.
3. **Silent complaints** — Patient grievances go unrecorded because there is no accessible feedback channel after discharge.

**PatientConnect solves all three** via WhatsApp — the channel already on every patient's phone — augmented by local open-source AI running entirely on-premise.

---

## What It Does

### For Patients (via WhatsApp)
- Receives discharge summary PDF and invoice immediately after discharge
- Gets appointment reminders (7 days, 24 hours, 2 hours before)
- Can confirm, reschedule, or cancel appointments via chat
- Submits feedback and complaints in their own language
- Receives urgency alerts with emergency contact details
- Family card support — one phone number for multiple family members

### For Hospital Staff (via Web Portal)
- Submit discharge data through a structured form
- View real-time WhatsApp message feed
- Manage open complaints with AI-generated summaries
- Monitor no-show risk per patient (XGBoost model, AUC 0.78)
- Visualise patient-doctor network graph
- Analytics dashboard with charts and KPI cards
- Demo controller to simulate patient interactions

---

## Architecture Overview

```
┌─────────────────────────────────────────────────┐
│              Staff Portal (Next.js)              │
│  Dashboard │ Discharge Form │ Analytics │ Demo   │
└────────────────────┬────────────────────────────┘
                     │ REST API
┌────────────────────▼────────────────────────────┐
│            API Gateway (FastAPI)                │
│  /api/discharge  /api/patients  /api/analytics  │
│  /webhook/whatsapp  /api/ml  /api/dashboard     │
└──┬───────────┬──────────┬──────────┬────────────┘
   │           │          │          │
   ▼           ▼          ▼          ▼
Celery      PostgreSQL  Redis     MinIO
Workers     + pgdata    Sessions  PDF Storage
   │
   ├─ PDF Generation (fpdf2)
   ├─ LLM Simplification (Ollama → llama3.2:3b)
   ├─ XGBoost No-Show Prediction
   ├─ Complaint Classification (Ollama zero-shot)
   └─ WhatsApp Delivery (Twilio Sandbox)
```

---

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | Next.js 14 + Tailwind CSS | Staff portal |
| Backend | FastAPI (Python 3.12) | REST API + webhook |
| Task Queue | Celery + Redis | Async PDF generation, reminders |
| Database | PostgreSQL 16 | All transactional data |
| Cache | Redis 7 | Session state, risk score cache |
| PDF | fpdf2 | Discharge summary + invoice generation |
| LLM | Ollama (llama3.2:3b) | Text simplification, classification, replies |
| ML | XGBoost + scikit-learn | No-show risk prediction |
| Storage | MinIO | PDF object storage (S3-compatible) |
| WhatsApp | Twilio Sandbox API | Message delivery + webhook |
| Tunnel | Cloudflare Tunnel | Expose local webhook to Twilio |
| Containers | Docker Compose | One-command local deployment |

---

## Project Structure

```
patient-engagement/
├── docker-compose.yml          # All 8 services
├── .env                        # Credentials (not committed)
├── .env.example                # Template for credentials
├── .gitignore
├── demo-start.bat              # Windows startup script
│
├── sql/
│   ├── init.sql                # Schema + indexes + seed doctors
│   ├── seed_data.sql           # 7 demo patients (incl. Lakshmi Devi)
│   └── seed_more_patients.sql  # 13 more patients for ML training
│
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── templates/              # PDF HTML templates (EN, HI, TE)
│   └── app/
│       ├── main.py             # FastAPI app entry point
│       ├── config.py           # Settings from .env
│       ├── worker.py           # Celery app + beat schedule
│       ├── database/
│       │   ├── postgres.py     # Connection pool
│       │   ├── redis_client.py # Session + pub/sub
│       │   └── graph.py        # Apache AGE graph queries (optional)
│       ├── models/schemas.py   # Pydantic request/response models
│       ├── routes/
│       │   ├── discharge.py    # POST /api/discharge
│       │   ├── patients.py     # Patient CRUD
│       │   ├── appointments.py # Appointment management
│       │   ├── webhook.py      # POST /webhook/whatsapp (Twilio)
│       │   ├── dashboard.py    # Stats, messages, SSE stream, demo
│       │   ├── analytics.py    # Charts data + graph network data
│       │   └── ml_admin.py     # Train model, view metrics
│       ├── services/
│       │   ├── whatsapp.py     # Twilio wrapper
│       │   ├── pdf_generator.py# fpdf2 PDF generation + MinIO upload
│       │   ├── llm_service.py  # Ollama (simplify, summarize, reply)
│       │   ├── conversation_manager.py  # WhatsApp state machine
│       │   ├── classifier_service.py    # Complaint classify + sentiment
│       │   ├── translation_service.py   # EN↔HI↔TE via Ollama
│       │   └── safety_checker.py        # Hallucination detection
│       ├── tasks/
│       │   ├── discharge_tasks.py  # Full discharge pipeline
│       │   ├── reminder_tasks.py   # Pre-appointment reminders
│       │   └── noshow_tasks.py     # No-show detection + handling
│       └── ml/
│           ├── feature_engineer.py # Extract 11 features from DB
│           ├── trainer.py          # XGBoost training + metrics
│           └── noshow_predictor.py # Inference (XGBoost or rule-based)
│
└── frontend/
    ├── Dockerfile
    ├── package.json
    └── src/
        ├── app/
        │   ├── page.tsx            # Dashboard (live stats + feed)
        │   ├── discharge/page.tsx  # Discharge form
        │   ├── patients/page.tsx   # Patient list + risk badges
        │   ├── complaints/page.tsx # Complaint management
        │   ├── analytics/page.tsx  # Charts dashboard
        │   ├── graph/page.tsx      # Force-directed network graph
        │   └── demo/page.tsx       # Demo controller + WhatsApp UI
        ├── components/Navbar.tsx   # Sidebar with ML status chip
        ├── lib/api.ts              # All API calls (relative URLs)
        └── types/index.ts          # TypeScript interfaces
```

---

## Demo Data

20 synthetic patients loaded at startup:

| Patient | Phone | Risk | Language | Notes |
|---|---|---|---|---|
| **Lakshmi Devi** | **+91 7801081329** | Medium | Telugu | **Primary demo patient** |
| Ravi Kumar | +91 7801081329 | Low | Hindi | Same family card as Lakshmi |
| Mohammed Irfan | +91 9876543210 | High | English | 2 no-shows |
| Priya Sharma | +91 9988776655 | Medium | Hindi | |
| Suresh Reddy | +91 8877665544 | Low | Telugu | |
| Anitha Rao | +91 7766554433 | High | English | 2 no-shows |
| + 14 more patients | — | Mixed | Mixed | For ML training |

---

## AI / ML Features

### XGBoost No-Show Predictor
- **Features**: historical no-show rate, lead time, day of week, age, gender, language, appointment type, family reliability, 24h reminder sent
- **Training data**: 76 historical appointments across 20 patients
- **Performance**: AUC ~0.78, F1 ~0.67 on holdout set
- **Auto-trains** on first startup if no model exists
- Falls back to rule-based scoring when model unavailable

### LLM (Ollama — llama3.2:3b, runs locally)
- **Discharge simplification** — converts clinical text to plain English for PDF
- **Complaint summarisation** — 2-line staff summary from patient messages
- **Contextual replies** — generates empathetic responses for unrecognised messages
- **Zero-shot classification** — complaint category + urgency from message text

### Conversation State Machine
```
States: IDLE → FAMILY_DISAMBIGUATION → AWAITING_FEEDBACK
        → AWAITING_FEEDBACK_TEXT → RESCHEDULING
```
- Handles family cards (multiple patients, one phone number)
- Urgency detection in EN/HI/TE (deterministic keyword matching, safety-critical)
- Auto-classifies complaints → creates tickets → sends acknowledgement

---

## WhatsApp Flow

```
Discharge submitted
    ↓ (Celery async)
LLM simplifies instructions (English, 150 words max)
    ↓
Safety check (no hallucinated numbers/drugs)
    ↓
fpdf2 generates Discharge Summary PDF + Invoice PDF
    ↓
PDFs uploaded to MinIO → public URL via Cloudflare tunnel
    ↓
Twilio sends 3 WhatsApp messages:
  1. Text: "Your discharge documents are ready..."
  2. Document: Discharge_Summary_Lakshmi_Devi.pdf
  3. Document: Invoice_INV-XXXXX.pdf
    ↓ (T+24h, scheduled by Celery Beat)
Feedback request: "Rate your experience 1-4"
    ↓
Patient replies → webhook → conversation manager
  Rating stored → ask for text → classify → ticket if complaint
    ↓ (T-24h before appointment)
Appointment reminder with CONFIRM/RESCHEDULE option
    ↓ (T+2h after missed appointment)
No-show detected → rescheduling flow with available slots
```

---

## Setup & Running

### Prerequisites
- Docker Desktop
- cloudflared (for WhatsApp webhook tunnel)
- Twilio account (free sandbox)

### First-Time Setup

**1. Clone and configure:**
```bat
cd patient-engagement
copy .env.example .env
notepad .env   # Add Twilio credentials
```

**2. Add to `.env`:**
```
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=xxxxxxxxxxxxxxxx
TWILIO_WHATSAPP_FROM=whatsapp:+14155238886
```

**3. Start all services:**
```bat
docker compose up -d
```

**4. Load seed data (first time only):**
```bat
docker exec -i patient-engagement-postgres-1 psql -U postgres -d patientdb < sql\seed_data.sql
docker exec -i patient-engagement-postgres-1 psql -U postgres -d patientdb < sql\seed_more_patients.sql
```

**5. Train ML model:**
```bat
curl -X POST http://localhost:8080/api/ml/train/sync
```

**6. Pull Ollama model (first time, ~2GB):**
```bat
docker exec patient-engagement-ollama-1 ollama pull llama3.2:3b
```

### Every Session

```bat
# Terminal 1 — services
docker compose up -d

# Terminal 2 — tunnel
cloudflared tunnel --url http://localhost:8080
# Copy the URL shown (e.g. https://abc-xyz.trycloudflare.com)

# Update .env → TUNNEL_BASE_URL=https://abc-xyz.trycloudflare.com
# Update Twilio console → Sandbox Settings → Webhook URL:
#   https://abc-xyz.trycloudflare.com/webhook/whatsapp

docker compose up -d api   # Restart API to pick up new tunnel URL
```

### Stop Everything

```bat
docker compose down          # Stop (keeps data)
docker compose down -v       # Stop + wipe all data
```

---

## URLs

| Service | URL | Credentials |
|---|---|---|
| Staff Portal | http://localhost:3001 | — |
| API Docs (Swagger) | http://localhost:8080/docs | — |
| ML Metrics | http://localhost:8080/api/ml/metrics | — |
| MinIO Console | http://localhost:9001 | minioadmin / minioadmin |
| Celery Flower | http://localhost:5555 | — |

---

## Key API Endpoints

| Method | Path | Description |
|---|---|---|
| POST | /api/discharge | Submit discharge → triggers full pipeline |
| GET | /api/patients | List all patients |
| GET | /api/dashboard/stats | KPI numbers |
| GET | /api/dashboard/stream | SSE live event stream |
| POST | /webhook/whatsapp | Twilio inbound webhook |
| POST | /api/ml/train/sync | Train XGBoost model |
| GET | /api/ml/metrics | Model performance metrics |
| GET | /api/analytics/graph-data | Network graph nodes + edges |
| POST | /api/demo/simulate-reply | Inject patient message (demo) |
| POST | /api/demo/trigger | Trigger pipeline actions (demo) |

---

## Analytics Dashboard

- **KPI Cards** — Discharges, Avg Feedback Rating, No-Show Rate%, Response Rate%
- **Appointment Outcomes** — Area chart (attended vs no-show over time)
- **No-Show Risk Distribution** — Donut (High / Medium / Low)
- **Complaint Categories** — Horizontal bar (Billing, Staff, Facility, Clinical)
- **Feedback Ratings** — Bar chart (1=Poor to 4=Excellent)
- **Message Volume** — Area chart (inbound vs outbound, 7/14/30 day range)
- **Language Distribution** — Donut (English / Hindi / Telugu)
- **Discharge Pipeline** — Status breakdown
- **Patient Risk Table** — Per-patient no-show rate with progress bar

---

## Network Graph (`/graph`)

Force-directed visualisation of all patient-doctor relationships:

- 🔴 Red circles = High-risk patients
- 🟡 Amber circles = Medium-risk patients
- 🟢 Green circles = Low-risk patients
- 🔷 Blue diamonds = Doctors (size = patient count)
- 🟣 Purple squares = Family cards
- 🔶 Orange triangles = Open complaints
- Green edges = Good attendance history
- Amber edges = Some no-shows
- Red edges = Frequent no-shows
- Purple edges = Family links

---

## Compliance Notes

- All data stored locally — no PHI sent to external cloud services
- LLM (Ollama) runs entirely on-premise
- PDFs served via temporary signed-URL proxy (Cloudflare tunnel)
- WhatsApp delivery requires patient opt-in (Twilio sandbox join word)
- Complaint urgency detection is deterministic keyword-based (not ML-only) for safety-critical escalation
- DPDP Act consent flow: explicit opt-in before any WhatsApp communication

---

## Known Limitations (Demo Version)

1. **Tunnel URL changes** on every cloudflared restart — must update `.env` + Twilio console each time
2. **Telugu/Hindi PDFs** — fpdf2 uses Helvetica which doesn't support Devanagari/Telugu script; PDFs are generated in English regardless of patient language preference
3. **Ollama cold start** — First LLM call after container start takes 10–30 seconds to load model
4. **5 sandbox recipients** — Twilio sandbox limits outbound messages to numbers that have joined
5. **Graph queries** — Apache AGE (graph extension) disabled; using standard PostgreSQL with graceful fallback

---

## Roadmap

### Phase 2 (Next)
- IndicTrans2 translation pipeline (EN↔HI↔TE)
- IndicBERT fine-tuned complaint classifier
- Unicode PDF support (Noto fonts embedded in fpdf2)
- Named Cloudflare tunnel (stable URL, no reconfiguration)

### Phase 3
- Apache AGE graph extension (complex relationship queries)
- MLflow experiment tracking
- Multi-hospital / multi-department support
- DPDP Act consent management portal

---

## Built With

- **Backend**: FastAPI, Celery, psycopg2, fpdf2, Jinja2, XGBoost, scikit-learn, pandas
- **Frontend**: Next.js 14, Tailwind CSS, Recharts, react-force-graph-2d, lucide-react
- **Infrastructure**: Docker Compose, PostgreSQL 16, Redis 7, MinIO, Ollama
- **Integrations**: Twilio WhatsApp API, Cloudflare Tunnel

---

*Built as a demo system for hospital patient engagement. For production deployment, additional security hardening, DPDP Act compliance review, and medical regulatory approval are required.*
