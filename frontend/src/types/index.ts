export type ProjectStatus = 'created' | 'processing' | 'analyzed' | 'failed'

export interface Project {
  id: string
  name: string
  description?: string
  highway_number?: string
  chainage_start?: string
  chainage_end?: string
  state?: string
  status: ProjectStatus
  created_at: string
  updated_at: string
  document_count: number
  observation_count: number
}

export type DocumentType =
  | 'dpr' | 'technical_schedule' | 'boq' | 'cost_estimate'
  | 'gad' | 'drawing' | 'survey_report' | 'irc_code'
  | 'morth_spec' | 'nhai_circular' | 'supporting' | 'other'

export type DocumentStatus =
  | 'uploaded' | 'extracting' | 'extracted' | 'analyzing' | 'analyzed' | 'failed'

export type ExtractionMethod =
  | 'azure_di' | 'pymupdf' | 'pdfplumber' | 'python_docx' | 'openpyxl' | 'ocr' | 'combined'

export interface Document {
  id: string
  project_id: string
  filename: string
  original_filename: string
  file_size?: number
  mime_type?: string
  document_type: DocumentType
  status: DocumentStatus
  extraction_method?: ExtractionMethod
  page_count?: number
  extraction_confidence?: number
  error_message?: string
  created_at: string
  updated_at: string
}

export type ObservationSeverity = 'critical' | 'major' | 'minor' | 'advisory'
export type ObservationCategory =
  | 'cross_document' | 'boq_validation' | 'completeness'
  | 'technical_compliance' | 'geometry' | 'structure' | 'cost' | 'survey' | 'other'
export type ObservationStatus =
  | 'open' | 'accepted' | 'rejected' | 'resolved' | 'clarification_requested' | 'inconclusive'

export interface SourceDocument {
  document_name: string
  page?: number
  extract?: string
}

export interface Observation {
  id: string
  project_id: string
  observation_number?: string
  category: ObservationCategory
  severity: ObservationSeverity
  title: string
  description: string
  status: ObservationStatus
  source_documents?: SourceDocument[]
  extracted_values?: Record<string, unknown>
  expected_value?: string
  actual_value?: string
  discrepancy?: string
  applicable_clause?: string
  clause_source?: string
  clause_text?: string
  recommended_action?: string
  confidence?: number
  is_ai_generated: boolean
  expert_review_required: boolean
  validation_method?: string
  reviewer_notes?: string
  reviewed_by?: string
  reviewed_at?: string
  created_at: string
  updated_at: string
}

export interface ValidationSummary {
  total: number
  critical: number
  major: number
  minor: number
  advisory: number
  open: number
  resolved: number
  by_category: Record<string, number>
}

export interface Page {
  id: string
  document_id: string
  page_number: number
  text_content?: string
  tables?: unknown[]
  extraction_method?: string
  confidence?: number
}
