# Concept Note — NHAI Hackathon 8.0
## AI-Powered DPR Review & Validation System

---

### 1. Executive Summary

We present an AI-powered system that automates the review of Detailed Project Reports (DPRs) for National Highway projects. The system processes multiple DPR-related documents simultaneously, extracts structured engineering information, runs deterministic cross-document validation, identifies inconsistencies, and generates evidence-backed review observations — each linked to its source document, page, extracted value, and applicable IRC/MoRTH clause.

The system is designed to **assist, not replace**, NHAI's Principal and Domain Experts. Every machine-generated finding is clearly marked as AI-generated and flagged for expert review before any action is taken.

---

### 2. Problem Being Solved

As stated in the NHAI Hackathon 8.0 problem statement:

- DPR submissions run into several thousand pages across reports, drawings, technical schedules, BOQs, cost estimates and survey data
- Review is currently largely manual and sample-based — not exhaustive
- Observation quality depends on the experience and workload of the reviewing officer
- IRC/MoRTH compliance is verified manually against an evolving body of references
- BOQ arithmetic errors and duplicate items often surface only at the execution stage

Our system addresses all five problem areas identified by NHAI:

| Area | NHAI Requirement | Our Implementation |
|------|-----------------|-------------------|
| i | Automated information extraction | Azure DI + Python fallback parsers, LLM-based structured extraction |
| ii | Technical validation | IRC code compliance checks (design speed, lane width, shoulder width) |
| iii | Technical schedule validation | Cross-document structure chainage and dimension comparison |
| iv | Completeness and consistency checks | Missing document detection, field completeness, cross-reference validation |
| v | Automated observation generation | Structured observations with evidence, severity, source, clause, action |

---

### 3. Methodology

#### 3.1 Document Processing

1. **Primary extraction**: Azure Document Intelligence (prebuilt-layout model) for text, tables, and structure
2. **Automatic fallback**: If Azure DI is unavailable or returns insufficient content, the system automatically switches to Python-based parsers:
   - PyMuPDF — fast text and table extraction from PDFs
   - pdfplumber — alternative PDF parser with better table detection
   - Tesseract OCR — for scanned/image-only PDFs
   - python-docx — for Word documents
   - openpyxl/pandas — for Excel and CSV files
3. Both paths produce **identical normalized output**: pages, text, tables, page numbers, extraction method, confidence

#### 3.2 Structured Information Extraction

A configurable LLM (OpenAI GPT-4o, Anthropic Claude, Azure OpenAI, or Ollama) extracts:
- Project identification (highway number, chainage, length, states)
- Road geometry (lane count, lane width, design speed, median/shoulder width, terrain)
- Structure inventory (bridges, culverts, underpasses — with chainage, span, dimensions)
- BOQ items (item number, description, unit, quantity, rate, amount)
- Cost estimates (component-wise breakdown, total project cost, base year)

The LLM is instructed to **return null for any field not found** — it never invents values.

#### 3.3 Validation Engine

All validation is **deterministic Python** wherever possible. The LLM is used only for natural language description generation, not for calculations.

**Cross-document validation**:
- Project length consistency across DPR and technical schedule (tolerance: 100m)
- Road geometry parameter comparison (lane width, design speed, shoulder width, median width)
- Structure chainage matching between DPR and technical schedule (tolerance: 200m)
- Structure dimension (span) comparison across documents
- Structures present in DPR but absent from technical schedule
- Total project cost consistency across DPR and cost estimate documents

**BOQ validation** (fully arithmetic):
- Item amount = Quantity × Rate (recalculated for every line item)
- Subtotal verification
- Grand total verification (sum of all line items)
- Duplicate item detection
- Zero/negative quantity detection

**Completeness validation**:
- Required document types present (DPR, BOQ, technical schedule, cost estimate, survey report, GAD)
- Required fields present within each document type
- Cross-reference checks (e.g., structures in DPR reflected in technical schedule)

**Technical compliance**:
- Design speed vs IRC SP:84-2014 / IRC:73-1980 minimums
- Lane width vs IRC:86-1983 minimums
- Shoulder width vs IRC:86-1983 minimums
- Uploaded IRC/MoRTH/NHAI circular documents: LLM-assisted clause extraction and comparison

#### 3.4 Observation Generation

Each finding is converted to a structured observation with:
- Observation ID (OBS-001, OBS-002, ...)
- Category (cross_document / boq_validation / completeness / technical_compliance / geometry / structure / cost)
- Severity (Critical / Major / Minor / Advisory)
- Title and description
- Source documents with page references and extracted value quotes
- Extracted values from each document (side-by-side comparison)
- Applicable IRC/MoRTH clause with clause text
- Recommended corrective action
- Confidence score and validation method (deterministic / LLM / hybrid)
- AI-generated flag and expert review required flag

#### 3.5 Normalization

Before any comparison, all values are normalized:
- **Chainage**: handles 123+456, Km 123/456, 123.456 km, plain meters → all converted to float meters
- **Units**: m, km, mm, cm, m², ha, m³, t, INR/lakh/crore → SI base units
- **Structure types**: "Minor Bridge", "minor bridge", "MB" → canonical forms
- **Road categories**: NH, National Highway, SH, State Highway → standard labels

---

### 4. Technology Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, Recharts |
| Backend | Python 3.10+, FastAPI, SQLAlchemy, SQLite |
| Document Intelligence | Azure Document Intelligence (prebuilt-layout) |
| Fallback Parsing | PyMuPDF, pdfplumber, python-docx, openpyxl |
| OCR | Tesseract via pytesseract |
| LLM | Configurable: OpenAI / Anthropic / Azure OpenAI / Ollama |
| Report Generation | ReportLab (PDF), xlsxwriter (Excel), JSON |
| Database | SQLite (portable, no server required) |

All components are **modular and swappable**. The LLM provider is configured via a single environment variable — no code changes needed to switch providers.

---

### 5. Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   React Frontend                         │
│  Dashboard | Projects | Documents | Analysis | Reports   │
└───────────────────────┬─────────────────────────────────┘
                        │ REST API
┌───────────────────────▼─────────────────────────────────┐
│                   FastAPI Backend                        │
│                                                          │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────┐  │
│  │  Document   │  │  Extraction  │  │   Validation   │  │
│  │  Processor  │  │   Service    │  │    Engine      │  │
│  │             │  │              │  │                │  │
│  │ Azure DI    │  │  LLM-based   │  │ Cross-doc      │  │
│  │     ↓       │  │  structured  │  │ BOQ arithmetic │  │
│  │ PyMuPDF     │  │  JSON output │  │ Completeness   │  │
│  │     ↓       │  │              │  │ IRC compliance │  │
│  │ pdfplumber  │  └──────────────┘  └────────────────┘  │
│  │     ↓       │                                         │
│  │ OCR         │  ┌──────────────┐  ┌────────────────┐  │
│  └─────────────┘  │  Observation │  │    Report      │  │
│                   │   Service    │  │   Generator    │  │
│                   │              │  │                │  │
│                   │  Evidence    │  │ PDF/Excel/JSON │  │
│                   │  Tracing     │  │                │  │
│                   └──────────────┘  └────────────────┘  │
│                                                          │
│  SQLite DB: Projects | Documents | Pages | Observations  │
└─────────────────────────────────────────────────────────┘
```

---

### 6. Key Design Principles

**Evidence-first**: Every observation contains the exact document name, page number, and extracted text that produced it. Observations without sufficient evidence are marked "inconclusive".

**No fabrication**: The LLM extraction prompt explicitly instructs the model to return null for fields not found in the document. The validation engine never invents discrepancies.

**Deterministic arithmetic**: BOQ recalculation, chainage comparison, unit conversion — all done in Python with no AI involvement. The LLM only writes natural language descriptions of findings that Python already detected.

**Clause integrity**: IRC/MoRTH clause numbers are only included when either (a) sourced from the documented IRC known minimums table in the codebase (with explicit reference), or (b) extracted from an uploaded reference document. Fabricated clause numbers are never generated.

**Graceful degradation**: Azure DI unavailable → Python parsers. LLM unavailable → deterministic observations only (without narrative descriptions). No single point of failure.

**Human-in-the-loop**: The review workflow allows NHAI engineers to Accept, Reject, Resolve, or Request Clarification on each observation with notes. All reports carry the disclaimer that findings are AI-generated and require expert verification.

---

### 7. Intended Application

The system is intended for use by NHAI's DPR appraisal teams during the initial review phase of DPR submissions. It:

1. Reduces the time to identify obvious errors from days to minutes
2. Ensures exhaustive coverage — every BOQ line item is checked arithmetically, not just a sample
3. Produces consistent, structured observations regardless of reviewer experience or workload
4. Provides a traceable audit trail of what was checked, what was found, and what action was taken
5. Frees senior engineers to focus on judgment-intensive review rather than mechanical checking

---

### 8. Limitations and Future Development

**Current limitations**:
- Drawing/GAD analysis relies on text extraction; native image analysis of engineering drawings requires computer vision models (future development)
- LLM extraction quality depends on document clarity; dense tables in scanned PDFs may need post-processing
- IRC code compliance is currently based on documented known minimums; full compliance requires uploading all relevant IRC code documents
- Large DPR submissions (1000+ pages) require chunked processing with potential for missed cross-references

**Future development**:
- Computer vision-based drawing analysis (dimension extraction from GADs)
- Fine-tuned domain-specific model for highway engineering document understanding
- Integration with NHAI's document management system
- Automated chainage-plot generation for structure location verification
- Multi-language support for regional language DPR components
- Real-time collaborative review with multiple NHAI officers

---

### 9. Evaluation Criteria Alignment

| Criterion | Marks | Our Approach |
|-----------|-------|-------------|
| Innovation level | 30 | Azure DI + Python fallback cascade; provider-agnostic LLM; deterministic validation engine with evidence tracing |
| Feasibility | 30 | Fully working prototype; runs locally without cloud services; tested end-to-end pipeline |
| Scalability & Sustainability | 20 | Modular services; SQLite (upgradeable to PostgreSQL); background processing; configurable LLM provider |
| Presentation & Documentation | 20 | Professional NHAI-style dashboard; complete README; API docs via Swagger; this concept note |
