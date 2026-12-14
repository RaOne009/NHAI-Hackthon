"""
Completeness validation: check for missing documents, sections, and parameters.
"""
import logging
from typing import List, Dict, Any, Set

logger = logging.getLogger(__name__)


# Expected document types for a complete DPR submission
EXPECTED_DOCUMENT_TYPES = {
    "dpr": "DPR Main Report",
    "technical_schedule": "Technical Schedule",
    "boq": "Bill of Quantities (BOQ)",
    "cost_estimate": "Cost Estimate",
    "survey_report": "Survey Report",
    "gad": "General Arrangement Drawings (GAD)",
}

# Required fields by document type
REQUIRED_FIELDS = {
    "dpr": [
        ("project_info.project_name", "Project name"),
        ("project_info.highway_number", "Highway number"),
        ("project_info.project_length_km", "Project length"),
        ("project_info.chainage_start", "Start chainage"),
        ("project_info.chainage_end", "End chainage"),
        ("road_geometry.lane_count", "Lane count"),
        ("road_geometry.design_speed_kmph", "Design speed"),
        ("road_geometry.total_road_width_m", "Total road width"),
    ],
    "technical_schedule": [
        ("structures.structures", "Structure list"),
        ("road_geometry.lane_width_m", "Lane width"),
    ],
    "boq": [
        ("boq.items", "BOQ items"),
        ("boq.grand_total", "BOQ grand total"),
    ],
    "cost_estimate": [
        ("cost_estimate.total_project_cost_crore", "Total project cost"),
    ],
}


def _get_nested(d: Dict, path: str) -> Any:
    """Get nested dict value by dot-notation path."""
    keys = path.split(".")
    for k in keys:
        if not isinstance(d, dict):
            return None
        d = d.get(k)
        if d is None:
            return None
    return d


def validate_document_completeness(extracted_docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Check for missing required document types."""
    findings = []
    present_types: Set[str] = {doc.get("document_type", "") for doc in extracted_docs}

    for doc_type, label in EXPECTED_DOCUMENT_TYPES.items():
        if doc_type not in present_types:
            findings.append({
                "type": "missing_document",
                "field": "document_type",
                "severity": "major" if doc_type in ("dpr", "boq", "cost_estimate") else "minor",
                "discrepancy": f"Required document not uploaded: {label} ({doc_type})",
                "source_docs": [],
                "values": {"missing_document_type": doc_type, "label": label},
            })

    return findings


def validate_field_completeness(extracted_docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Check for missing required fields within each document."""
    findings = []

    for doc in extracted_docs:
        doc_type = doc.get("document_type", "other")
        required = REQUIRED_FIELDS.get(doc_type, [])

        for field_path, label in required:
            value = _get_nested(doc, field_path)

            is_missing = (
                value is None
                or value == ""
                or (isinstance(value, list) and len(value) == 0)
            )

            if is_missing:
                findings.append({
                    "type": "missing_field",
                    "field": field_path,
                    "severity": "minor",
                    "discrepancy": (
                        f"Required field '{label}' not found or empty "
                        f"in {doc['document_name']}"
                    ),
                    "source_docs": [doc["document_name"]],
                    "values": {"document": doc["document_name"], "field": label},
                })

    return findings


def validate_cross_reference_completeness(
    extracted_docs: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    Check that parameters present in one document also appear in related documents.
    Example: structures in DPR should also appear in technical schedule.
    """
    findings = []

    dpr_docs = [d for d in extracted_docs if d.get("document_type") == "dpr"]
    schedule_docs = [d for d in extracted_docs if d.get("document_type") == "technical_schedule"]

    if not dpr_docs or not schedule_docs:
        return findings

    for dpr in dpr_docs:
        dpr_structs = dpr.get("structures", {}).get("structures", [])
        if not dpr_structs:
            continue

        for sched in schedule_docs:
            sched_structs = sched.get("structures", {}).get("structures", [])
            if not sched_structs and dpr_structs:
                findings.append({
                    "type": "cross_reference_missing",
                    "field": "structures",
                    "severity": "major",
                    "discrepancy": (
                        f"{dpr['document_name']} lists {len(dpr_structs)} structures "
                        f"but {sched['document_name']} contains no structure data"
                    ),
                    "source_docs": [dpr["document_name"], sched["document_name"]],
                    "values": {
                        dpr["document_name"]: f"{len(dpr_structs)} structures",
                        sched["document_name"]: "0 structures extracted",
                    },
                })

    return findings


def run_all_completeness_validations(
    extracted_docs: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    findings = []
    findings.extend(validate_document_completeness(extracted_docs))
    findings.extend(validate_field_completeness(extracted_docs))
    findings.extend(validate_cross_reference_completeness(extracted_docs))
    return findings
