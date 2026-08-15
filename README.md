# SalesPilot 🚀

> **AgentHack submission** — Autonomous AI sales agent that runs the full B2B pipeline end-to-end without human intervention.

[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-blue)](https://react.dev)
[![LangChain](https://img.shields.io/badge/LangChain-0.3-purple)](https://langchain.com)
[![pgvector](https://img.shields.io/badge/pgvector-0.3-orange)](https://github.com/pgvector/pgvector)

---

## What It Does

SalesPilot is a **fully autonomous AI sales agent** that takes a company's knowledge base and ICP (Ideal Customer Profile) and runs the complete outbound sales workflow without human input:

```
RAG Knowledge Intake
        ↓
ICP Definition
        ↓
Lead Discovery (Tavily web search)
        ↓
Cheap Filter (gpt-4o-mini — rules-based discard)
        ↓
Deep Research (cited facts, source URLs enforced)
        ↓
Qualification Scoring (0-100, RAG-grounded)
        ↓
Service Matching (strictly from RAG store only)
        ↓
Decision-Maker ID (Apollo/Hunter adapter)
        ↓
Outreach Generation (role-personalized, evidence-backed)
        ↓
Follow-up Scheduler (APScheduler, auto-triggered)
        ↓
Response Classification (9 categories via LLM)
        ↓
Meeting Booking (Calendly webhook)
        ↓
WhatsApp SDR Alert (Twilio adapter)
```

Every stage transitions are real database state changes visible on a live Kanban board — **not a chatbot demo**.

---

## Quick Start (Demo Mode — No API Keys Needed)

```bash
# 1. Clone and configure
git clone <repo-url> && cd salespilot
cp .env.example .env
# DRY_RUN=true is already set in .env.example — demo mode is default

# 2. Launch all services
docker compose up --build

# 3. Open the dashboard
open http://localhost:5173
# Login: admin / changeme
```

In **demo mode** (`DRY_RUN=true` or no API keys), all external adapters are mocked:
- Search → returns 5 fixture companies (mix of good/bad ICP fits)
- Email → logs to stdout, zero spam
- WhatsApp → logs to stdout
- Enrichment → generates realistic fake contacts (name, email, role)
- LLM filters still run (requires `OPENAI_API_KEY`)

---

## Quick Start (Live Mode — Real API Keys)

```bash
cp .env.example .env
# Edit .env:
# OPENAI_API_KEY=sk-...
# TAVILY_API_KEY=tvly-...
# RESEND_API_KEY=re_...         (optional — for real email)
# TWILIO_ACCOUNT_SID=AC...      (optional — for real WhatsApp)
# DRY_RUN=false

docker compose up --build
```

---

## Architecture

| Service    | Port | Description                               |
|------------|------|-------------------------------------------|
| `postgres` | 5432 | PostgreSQL 16 + pgvector (long-term memory) |
| `redis`    | 6379 | Redis (short-term memory / caching)       |
| `backend`  | 8000 | FastAPI + Python 3.12                     |
| `frontend` | 5173 | React 18 + Vite + Tailwind CSS            |

### Backend Structure

```
backend/app/
├── adapters/          # Pluggable external services
│   ├── search.py      # Tavily / Mock
│   ├── enrichment.py  # Apollo / Mock
│   ├── email.py       # Resend / Mock
│   └── whatsapp.py    # Twilio / Mock
├── models/            # SQLAlchemy ORM + Alembic migrations
│   ├── lead.py        # Lead state machine + LeadEvent (long-term memory)
│   ├── outreach.py    # Outreach emails (inbound + outbound)
│   ├── icp.py         # Versioned ICP profiles
│   └── knowledge.py   # RAG knowledge + pgvector chunks
├── services/          # Business logic
│   ├── discovery.py   # Lead discovery
│   ├── filter.py      # Cheap filter (gpt-4o-mini)
│   ├── research.py    # Deep research + fact extraction
│   ├── qualification.py # 0-100 scoring
│   ├── matching.py    # Service matching (RAG-grounded)
│   ├── contacts.py    # Decision-maker identification
│   ├── outreach.py    # Email generation + sending
│   ├── responses.py   # Reply classification
│   ├── notifications.py # WhatsApp SDR alerts
│   └── scheduler.py   # APScheduler follow-up daemon
├── memory/
│   ├── short_term.py  # Redis
│   └── long_term.py   # Postgres (LeadEvent store)
└── routers/           # FastAPI endpoints
    ├── leads.py        # All pipeline actions
    ├── knowledge.py    # RAG intake
    ├── icp.py          # ICP management
    └── health.py       # Health + pipeline counts
```

---

## Pipeline States

```
discovered → potential → researching → qualified → contacted
                                                       ↓
                                              interested / meeting_scheduled
                                                       ↓
                                                  converted ✓

Terminal states: not_qualified | not_interested | do_not_contact
```

Each state transition is recorded in `LeadEvent` (long-term memory) with the LLM's full reasoning and timestamp.

---

## Key API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | System health + live pipeline counts |
| `POST` | `/api/leads/discover` | Run discovery against active ICP |
| `POST` | `/api/leads/batch_research` | Deep research all `potential` leads |
| `POST` | `/api/leads/batch_match_contacts` | Service match + enrich contacts |
| `POST` | `/api/leads/batch_outreach` | Generate + send outreach emails |
| `POST` | `/api/leads/{id}/mock_reply` | Simulate inbound reply (test classifier) |
| `POST` | `/api/leads/{id}/meeting_booked` | Calendly webhook (transition + WhatsApp) |
| `GET` | `/api/leads` | All leads for the Kanban board |
| `POST` | `/api/knowledge/upload` | Upload company knowledge (PDF/text) |
| `POST` | `/api/icp` | Set/update ICP |
| `GET` | `/api/docs` | Interactive Swagger UI |

---

## Memory Architecture

### Short-Term Memory (Redis)
- ICP cache, active session context
- TTL-based expiry

### Long-Term Memory (PostgreSQL — `lead_events`)
Every agent decision is persisted with:
```json
{
  "event_type": "qualified",
  "data": {
    "score": 87,
    "reasoning": "Strong ICP fit: Series A B2B SaaS, CRM pain confirmed by 3 sources"
  },
  "created_at": "..."
}
```

---

## Security

| Concern | Implementation |
|---------|---------------|
| Auth | HTTP Basic, `secrets.compare_digest` (timing-safe) |
| Secrets | All from `.env`, never hardcoded |
| Rate Limiting | `slowapi` — 200 req/min global default |
| SQL Injection | SQLAlchemy parameterized queries only |
| CORS | Allowlist: localhost:5173 only |
| Email Spam | `DRY_RUN=true` / `MockEmailAdapter` guard |
| LLM Hallucination | All facts enforced via structured output schema + source URL requirement |

---

## Development

```bash
# Backend tests
cd backend && pytest tests/ -v

# Lint
ruff check backend/
ruff format --check backend/

# Database migrations
cd backend && alembic upgrade head

# Frontend dev server
cd frontend && npm run dev
```

---

## Environment Variables

See [.env.example](.env.example) for all keys. Mandatory for live mode:

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | ✅ Live | LLM (gpt-4o, gpt-4o-mini, text-embedding-3-small) |
| `TAVILY_API_KEY` | ⚡ Recommended | Web search for lead discovery |
| `RESEND_API_KEY` | 💌 Optional | Real email sending |
| `TWILIO_*` | 📱 Optional | WhatsApp SDR notifications |
| `APOLLO_API_KEY` | 🔍 Optional | Contact enrichment |
| `DRY_RUN` | — | `true` = mock everything (default for demo) |

---

## Hackathon Judges — Demo Script

1. **Upload Knowledge**: Drop a company pitch deck PDF on the Knowledge Intake card.
2. **Set ICP**: Fill in target industry, size band, and buying signals.
3. **Run Discovery**: Click "Run Discovery" — watch the Kanban board populate.
4. **Batch Research**: Click "Batch Research Potential Leads" — see leads move to `researching` → `qualified`.
5. **Click any Lead Card**: Open the modal to see cited facts, 0-100 score, and reasoning.
6. **Match + Contacts**: Click "Match Services to Qualified Leads" — contacts appear in the modal.
7. **Send Outreach**: Click "Send Outreach" — check server logs for the mock email text.
8. **Simulate Reply**: In the modal, type a reply and click "Classify Reply" — watch the card move.
9. **Simulate Meeting**: Click "Simulate Meeting Booked" — watch the card hit `meeting_scheduled` and check logs for the WhatsApp notification.

---

## License

Hackathon project — AgentHack: Autonomous AI Sales Agent Challenge.
