# NHAI AI-Powered DPR Review & Validation System

An AI-powered system to automate the review of Detailed Project Reports (DPRs) for National Highway projects. Built for the NHAI Innovation Hackathon.

## Features

- **Multi-document upload**: DPR, Technical Schedules, BOQ, Cost Estimates, GADs, Survey Reports, IRC/MoRTH references
- **Azure Document Intelligence** with automatic Python fallback (PyMuPDF → pdfplumber → OCR)
- **Structured extraction**: Project info, road geometry, structures, BOQ items, cost estimates
- **Deterministic validation**: Cross-document checks, BOQ arithmetic, completeness checks, IRC compliance
- **LLM-enhanced observations**: Provider-agnostic (OpenAI, Anthropic, Azure OpenAI, Ollama)
- **Evidence-backed findings**: Every observation traces back to source documents and pages
- **Professional dashboard**: NHAI-style UI with filtering, review workflow, and report download
- **Report generation**: PDF, Excel, JSON export

---

## Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- Tesseract OCR (optional, for image-only PDFs)

### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate    # Mac/Linux

# Install dependencies
pip install -r requirements.txt

# Configure environment
copy .env.example .env
# Edit .env with your API keys (all optional for local testing)

# Start the server
uvicorn app.main:app --reload --port 8000
```

API docs available at: http://localhost:8000/api/docs

### 2. Frontend Setup

```bash
cd frontend

npm install
npm run dev
```

App available at: http://localhost:3000

---

## Environment Configuration

Edit `backend/.env`:

```env
# LLM (choose one provider)
LLM_PROVIDER=openai          # openai | anthropic | azure_openai | ollama
LLM_API_KEY=sk-...
LLM_MODEL=gpt-4o
LLM_BASE_URL=                # Optional, for custom endpoints/Ollama

# Azure Document Intelligence (optional — Python parsers used as fallback)
AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT=https://your-resource.cognitiveservices.azure.com/
AZURE_DOCUMENT_INTELLIGENCE_KEY=your_key
```

**The system works without any API keys.** Azure DI and LLM features are optional — deterministic validation runs entirely in Python.

---

## Architecture

```
backend/app/
├── main.py                        # FastAPI application
├── config.py                      # Settings from env vars
├── database.py                    # SQLite via SQLAlchemy
├── models/                        # DB models: Project, Document, Observation
├── schemas/                       # Pydantic request/response schemas
├── routers/                       # REST API endpoints
│   ├── projects.py                # CRUD + trigger analysis
│   ├── documents.py               # Upload, process, view pages
│   ├── observations.py            # List, filter, review
│   └── reports.py                 # PDF/Excel/JSON download
└── services/
    ├── azure_di_service.py        # Azure DI + fallback dispatcher
    ├── fallback_parser.py         # PyMuPDF, pdfplumber, docx, xlsx, OCR
    ├── llm_service.py             # Provider-agnostic LLM client
    ├── extraction_service.py      # LLM-based structured extraction
    ├── normalization.py           # Chainage, units, terminology
    ├── document_service.py        # Upload orchestration
    ├── analysis_service.py        # Project-level analysis pipeline
    ├── observation_service.py     # Findings → DB observations
    ├── report_service.py          # PDF/Excel/JSON generation
    └── validation/
        ├── cross_document.py      # DPR vs schedule comparisons
        ├── boq_validator.py       # BOQ arithmetic and duplicate checks
        ├── completeness.py        # Missing documents and fields
        └── compliance.py          # IRC/MoRTH technical standards
```

---

## Validation Scenarios

The system implements these validation checks:

| # | Check | Type | Category |
|---|-------|------|----------|
| 1 | Project length matches across DPR and schedule | Deterministic | Cross-document |
| 2 | Road geometry (lane width, design speed, shoulder) consistent | Deterministic | Geometry |
| 3 | Structure chainages match between DPR and technical schedule | Deterministic | Structure |
| 4 | Structure dimensions (span) consistent across documents | Deterministic | Structure |
| 5 | Structures in DPR present in technical schedule | Deterministic | Completeness |
| 6 | BOQ item amounts = Quantity × Rate | Deterministic | BOQ |
| 7 | BOQ grand total matches sum of line items | Deterministic | BOQ |
| 8 | Duplicate BOQ items detection | Deterministic | BOQ |
| 9 | Project cost consistent across DPR and cost estimate | Deterministic | Cost |
| 10 | Required documents present (DPR, BOQ, schedule, etc.) | Deterministic | Completeness |
| 11 | Design speed meets IRC minimum | Deterministic (IRC known minimums) | Compliance |
| 12 | Lane width meets IRC minimum | Deterministic (IRC known minimums) | Compliance |
| 13 | Compliance check against uploaded IRC/MoRTH documents | LLM-assisted | Compliance |

---

## Document Processing Pipeline

```
Upload → Save to disk
       → Extract (Azure DI → PyMuPDF → pdfplumber → OCR)
       → Save pages to DB
       → LLM structured extraction (project info, geometry, structures, BOQ)
       → Save structured JSON

Analyze → Load all structured data
        → Run all validation engines
        → Convert findings → Observations
        → Save to DB
```

---

## Adding Sample Documents

When NHAI sample documents are available:

1. Create a project via the UI
2. Upload documents and assign correct types (DPR, Technical Schedule, BOQ, etc.)
3. Click **Run Analysis**
4. View findings in **Validation Results**

---

## Tesseract OCR Installation (Optional)

For scanned PDFs, install Tesseract:
- Windows: https://github.com/UB-Mannheim/tesseract/wiki
- Add to PATH: `C:\Program Files\Tesseract-OCR`

---

## Notes

- All findings are labelled **AI-generated** and require expert review
- No values are fabricated — if data is not found in documents, fields are null
- Clause references are only included when found in uploaded reference documents or from documented IRC known minimums
- The LLM provider can be switched at any time via `.env` without code changes
