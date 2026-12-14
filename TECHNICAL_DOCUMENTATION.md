# Technical Documentation
## NHAI AI-Powered DPR Review & Validation System

---

## 1. Solution Architecture

### 1.1 Component Overview

```
┌──────────────────────────────────────────────────────────────────┐
│  React Frontend (TypeScript + Tailwind CSS)                       │
│                                                                    │
│  Dashboard → Projects → Upload → Analyze → Observations → Reports │
│                              ↕                                    │
│                       Evidence Viewer                              │
└────────────────────────────┬─────────────────────────────────────┘
                             │ HTTP REST (JSON)
                             │ /api/*
┌────────────────────────────▼─────────────────────────────────────┐
│  FastAPI Backend (Python 3.10+)                                   │
│                                                                    │
│  Routers: /projects /documents /observations /reports /health     │
│                                                                    │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │  Document Processing Pipeline                               │ │
│  │                                                             │ │
│  │  Upload → azure_di_service.py ──────→ Normalized Pages     │ │
│  │                   │ (on failure)                            │ │
│  │                   └→ fallback_parser.py                     │ │
│  │                        ├─ PyMuPDF (PDF, text)               │ │
│  │                        ├─ pdfplumber (PDF, tables)          │ │
│  │                        ├─ Tesseract OCR (scanned PDF)       │ │
│  │                        ├─ python-docx (DOCX)                │ │
│  │                        └─ openpyxl (XLSX/CSV)               │ │
│  └─────────────────────────────────────────────────────────────┘ │
│                                                                    │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │  Information Extraction (LLM)                               │ │
│  │                                                             │ │
│  │  extraction_service.py → llm_service.py                     │ │
│  │  Extracts: project_info | road_geometry | structures        │ │
│  │            boq_items | cost_estimate                        │ │
│  │  Provider: OpenAI | Anthropic | Azure OpenAI | Ollama       │ │
│  └─────────────────────────────────────────────────────────────┘ │
│                                                                    │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │  Normalization Layer                                        │ │
│  │  normalization.py                                           │ │
│  │  Chainage parsing | Unit conversion | Terminology mapping   │ │
│  └─────────────────────────────────────────────────────────────┘ │
│                                                                    │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │  Validation Engine (Deterministic Python)                   │ │
│  │                                                             │ │
│  │  cross_document.py  → project length, geometry,            │ │
│  │                        structures, cost                     │ │
│  │  boq_validator.py   → item amounts, totals, duplicates     │ │
│  │  completeness.py    → missing docs, missing fields,        │ │
│  │                        cross-references                     │ │
│  │  compliance.py      → IRC minimum standards,               │ │
│  │                        uploaded reference docs              │ │
│  └─────────────────────────────────────────────────────────────┘ │
│                                                                    │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │  Observation & Report Generation                            │ │
│  │  observation_service.py → DB observations with evidence     │ │
│  │  report_service.py      → PDF / Excel / JSON                │ │
│  └─────────────────────────────────────────────────────────────┘ │
│                                                                    │
│  SQLite Database                                                   │
│  Tables: projects | documents | document_pages | observations     │
└──────────────────────────────────────────────────────────────────┘
```

---

## 2. Database Schema

### projects
| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| name | VARCHAR | Project name |
| highway_number | VARCHAR | e.g. NH-44 |
| chainage_start | VARCHAR | e.g. 0+000 |
| chainage_end | VARCHAR | e.g. 45+600 |
| state | VARCHAR | State(s) |
| status | ENUM | created/processing/analyzed/failed |
| created_at | DATETIME | |

### documents
| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| project_id | UUID | FK → projects |
| original_filename | VARCHAR | Uploaded filename |
| file_path | VARCHAR | Disk path |
| document_type | ENUM | dpr/boq/technical_schedule/... |
| status | ENUM | uploaded/extracting/extracted/analyzing/analyzed/failed |
| extraction_method | ENUM | azure_di/pymupdf/pdfplumber/ocr/... |
| page_count | INTEGER | |
| extraction_confidence | FLOAT | 0–1 |
| extracted_text_path | VARCHAR | Path to extraction JSON |
| structured_data_path | VARCHAR | Path to structured JSON |

### document_pages
| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| document_id | UUID | FK → documents |
| page_number | INTEGER | 1-indexed |
| text_content | TEXT | Extracted text |
| tables | JSON | List of table dicts |
| extraction_method | VARCHAR | |
| confidence | FLOAT | |

### observations
| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| project_id | UUID | FK → projects |
| observation_number | VARCHAR | OBS-001, OBS-002... |
| category | ENUM | cross_document/boq_validation/completeness/... |
| severity | ENUM | critical/major/minor/advisory |
| title | VARCHAR | Short description |
| description | TEXT | Full observation text |
| status | ENUM | open/accepted/rejected/resolved/... |
| source_documents | JSON | [{doc_name, page, extract}, ...] |
| extracted_values | JSON | {doc_name: value, ...} |
| discrepancy | TEXT | Machine-readable discrepancy description |
| applicable_clause | VARCHAR | IRC clause reference |
| clause_source | VARCHAR | Which document the clause comes from |
| clause_text | TEXT | Full clause text |
| recommended_action | TEXT | Corrective action |
| confidence | FLOAT | 0–1 |
| is_ai_generated | BOOLEAN | Always true |
| expert_review_required | BOOLEAN | Always true |
| validation_method | VARCHAR | deterministic/llm/hybrid |
| reviewer_notes | TEXT | Engineer's review notes |
| reviewed_by | VARCHAR | Reviewing engineer name |
| reviewed_at | DATETIME | |

---

## 3. API Endpoints

All endpoints are documented at `http://localhost:8000/api/docs` (Swagger UI).

### Projects
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /api/projects/ | List all projects |
| POST | /api/projects/ | Create project |
| GET | /api/projects/{id} | Get project details |
| PUT | /api/projects/{id} | Update project |
| DELETE | /api/projects/{id} | Delete project |
| POST | /api/projects/{id}/analyze | Trigger analysis |
| GET | /api/projects/{id}/analysis-status | Poll analysis status |

### Documents
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /api/projects/{id}/documents/ | Upload documents (multipart) |
| GET | /api/projects/{id}/documents/ | List documents |
| PUT | /api/projects/{id}/documents/{doc_id}/type | Update document type |
| POST | /api/projects/{id}/documents/{doc_id}/reprocess | Re-extract document |
| GET | /api/projects/{id}/documents/{doc_id}/pages | Get extracted pages |
| GET | /api/projects/{id}/documents/{doc_id}/extracted-text | Raw extraction JSON |
| GET | /api/projects/{id}/documents/{doc_id}/structured-data | LLM extraction JSON |
| GET | /api/projects/{id}/documents/{doc_id}/download | Download original file |

### Observations
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /api/projects/{id}/observations/ | List observations (with filters) |
| GET | /api/projects/{id}/observations/summary | Severity/category summary |
| GET | /api/projects/{id}/observations/{obs_id} | Get observation detail |
| PATCH | /api/projects/{id}/observations/{obs_id} | Update review status |

### Reports
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /api/projects/{id}/reports/pdf | Download PDF report |
| GET | /api/projects/{id}/reports/excel | Download Excel report |
| GET | /api/projects/{id}/reports/json | Download JSON export |

---

## 4. Validation Logic

### 4.1 Cross-Document Validation

**Project Length Consistency**
```
Input: project_info.project_length_km from each document
Logic: compare all values; flag if difference > 0.1 km
Severity: major (>0.5 km), minor (0.1–0.5 km)
```

**Road Geometry Consistency**
```
Input: road_geometry.{lane_count, lane_width_m, total_road_width_m,
        design_speed_kmph, median_width_m, shoulder_width_m} from each doc
Logic: for each field, compare all extracted values
       tolerance: 0.1m for widths, 0 for discrete values
Severity: major for lane_width, design_speed; minor for others
```

**Structure Chainage Matching**
```
Input: structures.structures from DPR and technical_schedule docs
Logic: for each DPR structure:
         find matching structure in schedule (same type, within 200m)
         if no match → missing_in_schedule (major)
         if match found but chainage differs > 50m → chainage_offset (minor)
         if match found but span differs > 1m → dimension_mismatch (major)
Tolerance: 200m for matching, 50m for chainage offset alert
```

**Cost Consistency**
```
Input: cost_estimate.total_project_cost_crore and project_info.estimated_cost_crore
Logic: compare all cost figures; flag if range > 5% of minimum
Severity: critical (>20%), major (5–20%)
```

### 4.2 BOQ Validation

**Item Amount Verification**
```
For each BOQ item with quantity, rate, and amount:
  calculated = quantity × rate
  error = abs(calculated - stated)
  tolerance = max(stated × 0.01, 1.0)   # 1% or ₹1
  if error > tolerance → boq_item_amount_error
Severity: major if error > 5% of stated amount
```

**Grand Total Verification**
```
sum_of_items = sum(item.amount for all items with amounts)
error = abs(sum_of_items - stated_grand_total)
tolerance = stated_grand_total × 0.03   # 3%
if error > tolerance and error > 100 → boq_grand_total_error
Severity: critical (>10%), major (3–10%)
```

**Duplicate Detection**
```
Key = item_number + first 80 chars of description (lowercased)
If same key appears twice → boq_duplicate_item (major)
```

### 4.3 Completeness

**Required Documents**
```
Expected types: dpr, technical_schedule, boq, cost_estimate, survey_report, gad
If type not in uploaded documents:
  Severity: major for dpr/boq/cost_estimate, minor for others
```

**Required Fields**
```
DPR must have: project_name, highway_number, project_length_km,
               chainage_start, chainage_end, lane_count, design_speed_kmph,
               total_road_width_m
BOQ must have: items (non-empty), grand_total
Severity: minor for missing individual fields
```

### 4.4 Technical Compliance

**IRC Known Minimums (Hardcoded with explicit references)**
```
Design speed: NH, 4-lane, plain terrain → 100 km/h (IRC:SP:84-2014 Clause 4.1)
Design speed: NH, 2-lane, plain terrain → 100 km/h (IRC:73-1980 Table 1)
Lane width: 4-lane highways → 3.5 m (IRC:86-1983 Clause 5.4)
Shoulder width: 4-lane paved → 2.5 m (IRC:86-1983 Clause 5.6)
Median width: 4-lane divided → 5.0 m (IRC:SP:84-2014 Clause 7.1)
```

**Uploaded Reference Document Compliance**
```
If IRC/MoRTH/NHAI circular documents are uploaded:
  LLM extracts requirements from reference document text
  LLM compares against project parameter values
  Only findings with actual clause numbers included
  Returns empty list if no violations found
Validation method: llm (marked in observation)
```

---

## 5. Document Processing Pipeline

```
1. File Upload
   - Validate extension (pdf, docx, xlsx, csv, txt)
   - Save to data/uploads/{project_id}/{uuid}.{ext}
   - Create Document record (status=uploaded)

2. Extraction (background task)
   - Try Azure DI → normalize to standard page format
   - If Azure DI fails/unavailable/insufficient:
     → For PDF: PyMuPDF → pdfplumber → Tesseract OCR
     → For DOCX: python-docx
     → For XLSX: openpyxl
     → For CSV: pandas
   - Save pages to document_pages table
   - Save extraction JSON to disk
   - status = extracted

3. Structured Extraction (LLM, background)
   - Sample text (first 4000 + middle 4000 + last 4000 chars)
   - Run extraction prompts by document type
   - Return JSON matching defined schemas
   - Save structured JSON to disk
   - status = analyzed

4. Project Analysis (triggered manually)
   - Load all structured JSONs for project
   - Run all 4 validation engines
   - Convert findings to Observation records
   - status = analyzed
```

---

## 6. Normalized Output Structure

Both Azure DI and fallback parsers produce identical output:

```json
{
  "pages": [
    {
      "page_number": 1,
      "text": "extracted text content...",
      "tables": [
        {
          "row_count": 5,
          "col_count": 4,
          "cells": [["Header1", "Header2", "Header3", "Header4"], [...]]
        }
      ],
      "extraction_method": "pymupdf",
      "confidence": 0.80
    }
  ],
  "page_count": 42,
  "full_text": "complete concatenated text...",
  "tables": [...],
  "extraction_method": "pymupdf",
  "confidence": 0.80
}
```

---

## 7. LLM Configuration

The LLM service (`app/services/llm_service.py`) supports:

| Provider | LLM_PROVIDER value | Notes |
|----------|-------------------|-------|
| OpenAI | `openai` | GPT-4o, GPT-4, GPT-3.5-turbo |
| Anthropic | `anthropic` | Claude-3.5-sonnet, Claude-3-opus |
| Azure OpenAI | `azure_openai` | Requires LLM_BASE_URL |
| Ollama (local) | `ollama` | Requires Ollama running locally |
| Any OpenAI-compatible | `openai_compatible` | Set LLM_BASE_URL |

**All LLM prompts include explicit instructions:**
- Return null for fields not present in the document
- Do not invent or infer values
- Include page references when available
- Return only valid JSON

---

## 8. Performance Characteristics

| Operation | Approximate Time | Notes |
|-----------|-----------------|-------|
| PDF extraction (PyMuPDF) | 1–5s / 100 pages | Varies with PDF complexity |
| PDF extraction (pdfplumber) | 2–10s / 100 pages | Slower, better for tables |
| Tesseract OCR | 5–30s / page | Image-heavy scanned docs |
| LLM extraction | 5–15s / document | Depends on provider and model |
| BOQ validation | <1s / 1000 items | Pure Python arithmetic |
| Cross-doc validation | <1s | In-memory comparison |
| Report generation (PDF) | 2–5s | ReportLab |
| Report generation (Excel) | <1s | xlsxwriter |

---

## 9. Known Limitations

1. **Drawing analysis**: GAD and engineering drawings are processed for embedded text only. Actual dimension extraction from drawing geometry requires computer vision (not implemented in this prototype).

2. **Large documents**: DPRs with 1000+ pages are sampled (first/middle/last sections) for LLM extraction. Full document analysis requires document chunking with overlap.

3. **Scanned PDFs**: OCR quality depends on scan resolution and document clarity. Low-quality scans may produce poor text extraction.

4. **Table structure**: Complex merged-cell tables in PDFs may not extract correctly with pdfplumber. Azure DI handles these significantly better.

5. **IRC compliance depth**: Only documented known minimums are checked deterministically. Full IRC compliance requires uploading the complete IRC code documents.

6. **Multi-volume DPRs**: The system processes each document independently. Cross-volume structure tracking requires document relationship metadata not yet implemented.

---

## 10. Setup and Deployment

### Local Development

```bash
# Backend
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
# Edit .env with API keys
uvicorn app.main:app --reload --port 8000

# Frontend
cd frontend
npm install
npm run dev
```

### Environment Variables

```env
# Required for LLM-based extraction
LLM_PROVIDER=openai          # or anthropic / azure_openai / ollama
LLM_API_KEY=sk-...
LLM_MODEL=gpt-4o

# Optional - for custom endpoints (Azure OpenAI, Ollama)
LLM_BASE_URL=https://...

# Optional - for Azure Document Intelligence
AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT=https://...
AZURE_DOCUMENT_INTELLIGENCE_KEY=...

# App settings (defaults work for local development)
DATABASE_URL=sqlite:///./nhai_dpr.db
UPLOAD_DIR=../data/uploads
REPORTS_DIR=../data/reports
```

### Without API Keys

The system runs fully without any API keys:
- Document extraction uses PyMuPDF / pdfplumber / OCR
- BOQ arithmetic validation, completeness checks, and IRC minimum checks run entirely in Python
- LLM-dependent features (structured extraction, observation descriptions) are skipped gracefully
- Observations are still generated from deterministic validation findings

---

## 11. File Structure

```
nhai-dpr-review/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI app + CORS + router registration
│   │   ├── config.py               # Settings from .env via pydantic-settings
│   │   ├── database.py             # SQLAlchemy engine + session + init_db()
│   │   ├── models/
│   │   │   ├── project.py          # Project SQLAlchemy model
│   │   │   ├── document.py         # Document + enums
│   │   │   └── observation.py      # Observation + DocumentPage + enums
│   │   ├── schemas/
│   │   │   ├── project.py          # Pydantic request/response schemas
│   │   │   ├── document.py
│   │   │   └── observation.py
│   │   ├── routers/
│   │   │   ├── projects.py         # /projects endpoints
│   │   │   ├── documents.py        # /documents endpoints
│   │   │   ├── observations.py     # /observations endpoints
│   │   │   ├── reports.py          # /reports download endpoints
│   │   │   └── health.py           # /health status endpoint
│   │   └── services/
│   │       ├── llm_service.py      # Provider-agnostic LLM client
│   │       ├── azure_di_service.py # Azure DI + fallback dispatcher
│   │       ├── fallback_parser.py  # PyMuPDF, pdfplumber, docx, xlsx, OCR
│   │       ├── extraction_service.py # LLM structured extraction
│   │       ├── normalization.py    # Chainage, units, terminology
│   │       ├── document_service.py # Upload + processing orchestration
│   │       ├── analysis_service.py # Project analysis pipeline
│   │       ├── observation_service.py # Findings → DB observations
│   │       ├── report_service.py   # PDF/Excel/JSON generation
│   │       └── validation/
│   │           ├── cross_document.py  # DPR vs schedule comparisons
│   │           ├── boq_validator.py   # BOQ arithmetic + duplicates
│   │           ├── completeness.py    # Missing docs + fields
│   │           └── compliance.py      # IRC/MoRTH technical standards
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── App.tsx                 # Route definitions
│   │   ├── main.tsx                # React root + QueryClient
│   │   ├── index.css               # Tailwind + custom utilities
│   │   ├── types/index.ts          # TypeScript interfaces
│   │   ├── services/api.ts         # Axios API client
│   │   ├── components/
│   │   │   ├── Layout.tsx          # Sidebar + top bar
│   │   │   ├── SeverityBadge.tsx   # Severity/status badges
│   │   │   └── StatCard.tsx        # Stat display card
│   │   └── pages/
│   │       ├── Dashboard.tsx       # Overview + recent projects
│   │       ├── Projects.tsx        # Project list + create
│   │       ├── ProjectDetail.tsx   # Upload + manage documents
│   │       ├── Observations.tsx    # Filter + review observations
│   │       ├── EvidenceViewer.tsx  # Side-by-side evidence display
│   │       └── Reports.tsx         # Download reports
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.ts
├── data/
│   ├── uploads/                    # Uploaded documents (by project ID)
│   └── reports/                    # Generated reports
├── CONCEPT_NOTE.md
├── TECHNICAL_DOCUMENTATION.md
├── README.md
├── setup.bat
├── start-backend.bat
└── start-frontend.bat
```
