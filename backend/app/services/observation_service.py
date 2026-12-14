"""
Observation generation service.
Converts raw validation findings into structured Observation records.
"""
import logging
import uuid
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.models.observation import Observation, ObservationSeverity, ObservationCategory, ObservationStatus
from app.services.llm_service import llm_service
from app.config import settings

logger = logging.getLogger(__name__)

# Map finding types to observation categories
FINDING_CATEGORY_MAP = {
    "project_length_mismatch": ObservationCategory.CROSS_DOCUMENT,
    "geometry_mismatch": ObservationCategory.GEOMETRY,
    "structure_dimension_mismatch": ObservationCategory.STRUCTURE,
    "structure_chainage_offset": ObservationCategory.STRUCTURE,
    "structure_missing_in_schedule": ObservationCategory.STRUCTURE,
    "cost_mismatch": ObservationCategory.COST,
    "boq_item_amount_error": ObservationCategory.BOQ_VALIDATION,
    "boq_subtotal_error": ObservationCategory.BOQ_VALIDATION,
    "boq_grand_total_error": ObservationCategory.BOQ_VALIDATION,
    "boq_duplicate_item": ObservationCategory.BOQ_VALIDATION,
    "boq_invalid_quantity": ObservationCategory.BOQ_VALIDATION,
    "boq_schedule_structure_count_mismatch": ObservationCategory.BOQ_VALIDATION,
    "missing_document": ObservationCategory.COMPLETENESS,
    "missing_field": ObservationCategory.COMPLETENESS,
    "cross_reference_missing": ObservationCategory.COMPLETENESS,
    "design_speed_below_minimum": ObservationCategory.TECHNICAL_COMPLIANCE,
    "lane_width_below_minimum": ObservationCategory.TECHNICAL_COMPLIANCE,
    "shoulder_width_below_minimum": ObservationCategory.TECHNICAL_COMPLIANCE,
    "reference_doc_violation": ObservationCategory.TECHNICAL_COMPLIANCE,
}

SEVERITY_MAP = {
    "critical": ObservationSeverity.CRITICAL,
    "major": ObservationSeverity.MAJOR,
    "minor": ObservationSeverity.MINOR,
    "advisory": ObservationSeverity.ADVISORY,
}


def _generate_title(finding: Dict[str, Any]) -> str:
    """Generate a concise title from a finding."""
    titles = {
        "project_length_mismatch": "Project Length Discrepancy Across Documents",
        "geometry_mismatch": f"Road Geometry Mismatch: {finding.get('label', finding.get('field', ''))}",
        "structure_dimension_mismatch": f"Structure Dimension Mismatch at {finding.get('chainage', 'Unknown Chainage')}",
        "structure_chainage_offset": f"Structure Chainage Offset: {finding.get('structure_type', 'Structure')}",
        "structure_missing_in_schedule": f"Structure Missing in Technical Schedule at {finding.get('chainage', '')}",
        "cost_mismatch": "Project Cost Discrepancy",
        "boq_item_amount_error": f"BOQ Item Amount Error: Item {finding.get('item_number', '?')}",
        "boq_subtotal_error": "BOQ Subtotal Calculation Error",
        "boq_grand_total_error": "BOQ Grand Total Does Not Match Sum of Items",
        "boq_duplicate_item": f"Duplicate BOQ Item: {finding.get('item_number', '?')}",
        "boq_invalid_quantity": f"Invalid BOQ Quantity: Item {finding.get('item_number', '?')}",
        "boq_schedule_structure_count_mismatch": "BOQ Structure Count vs Technical Schedule Mismatch",
        "missing_document": f"Missing Document: {finding.get('values', {}).get('label', 'Required document')}",
        "missing_field": f"Missing Required Field: {finding.get('values', {}).get('field', '')}",
        "cross_reference_missing": "Cross-Reference Data Missing",
        "design_speed_below_minimum": "Design Speed Below IRC Minimum",
        "lane_width_below_minimum": "Lane Width Below IRC Minimum",
        "shoulder_width_below_minimum": "Shoulder Width Below IRC Minimum",
        "reference_doc_violation": f"Technical Compliance Violation: {finding.get('applicable_clause', '')}",
    }
    return titles.get(finding["type"], f"Validation Finding: {finding['type']}")


def _build_recommended_action(finding: Dict[str, Any]) -> str:
    """Generate a recommended action string."""
    actions = {
        "project_length_mismatch": (
            "Verify project length across all documents. "
            "Reconcile discrepancies with the design team and update all documents consistently."
        ),
        "geometry_mismatch": (
            f"Reconcile {finding.get('label', 'geometry parameter')} across all documents. "
            "Ensure the design drawings, DPR, and technical schedule use consistent values."
        ),
        "structure_dimension_mismatch": (
            "Review bridge/structure design drawings and confirm correct span dimensions. "
            "Update the DPR and technical schedule to reflect the agreed design."
        ),
        "structure_chainage_offset": (
            "Verify the exact chainage location of this structure on survey plans. "
            "Update all documents with the correct chainage."
        ),
        "structure_missing_in_schedule": (
            "Add this structure to the technical schedule with complete details "
            "(type, chainage, span, dimensions, etc.)."
        ),
        "cost_mismatch": (
            "Review all cost estimates and reconcile differences. "
            "Identify the base year used in each document and confirm escalation factors."
        ),
        "boq_item_amount_error": (
            "Recalculate the item amount (Quantity × Rate) and correct the BOQ."
        ),
        "boq_subtotal_error": "Verify grouping and recalculate the subtotal.",
        "boq_grand_total_error": (
            "Recalculate the grand total by summing all BOQ items. Correct the stated grand total."
        ),
        "boq_duplicate_item": "Remove the duplicate entry or verify if it is intentional.",
        "boq_invalid_quantity": "Verify the quantity and correct if zero or negative entries are erroneous.",
        "missing_document": "Upload the missing document before proceeding with analysis.",
        "missing_field": "Provide the missing information in the document.",
        "design_speed_below_minimum": (
            "Review and revise the design speed to meet IRC requirements for this road category and terrain."
        ),
        "lane_width_below_minimum": (
            "Increase lane width to meet IRC minimum requirements. Update cross-sections accordingly."
        ),
        "shoulder_width_below_minimum": (
            "Increase shoulder width to meet IRC minimum requirements. Update cross-sections accordingly."
        ),
    }
    return actions.get(
        finding["type"],
        "Review this finding and take corrective action as appropriate. Consult a senior engineer.",
    )


async def findings_to_observations(
    findings: List[Dict[str, Any]],
    project_id: str,
    db: Session,
    use_llm_descriptions: bool = True,
) -> List[Observation]:
    """Convert raw validation findings to Observation records and save to DB."""
    observations = []
    counter = 1

    for finding in findings:
        obs_num = f"OBS-{counter:03d}"
        category = FINDING_CATEGORY_MAP.get(finding.get("type", ""), ObservationCategory.OTHER)
        severity = SEVERITY_MAP.get(finding.get("severity", "minor"), ObservationSeverity.MINOR)
        title = _generate_title(finding)

        # Build description
        description = finding.get("discrepancy", "")
        if use_llm_descriptions and settings.llm_configured and description:
            try:
                description = await llm_service.generate_observation_description(
                    finding=finding,
                    evidence=[{"text": str(finding.get("values", {}))}],
                )
            except Exception as e:
                logger.warning(f"LLM description generation failed, using fallback: {e}")

        # Build source documents list
        source_docs = []
        for doc_name in (finding.get("source_docs") or []):
            source_docs.append({
                "document_name": doc_name,
                "page": finding.get("page_reference"),
                "extract": str(finding.get("values", {}).get(doc_name, "")),
            })

        obs = Observation(
            id=str(uuid.uuid4()),
            project_id=project_id,
            observation_number=obs_num,
            category=category,
            severity=severity,
            title=title,
            description=description or finding.get("discrepancy", "No description available"),
            status=ObservationStatus.OPEN,
            source_documents=source_docs,
            extracted_values=finding.get("values"),
            discrepancy=finding.get("discrepancy"),
            applicable_clause=finding.get("applicable_clause"),
            clause_source=finding.get("clause_source"),
            clause_text=finding.get("clause_text"),
            recommended_action=_build_recommended_action(finding),
            confidence=0.90 if finding.get("validation_method") == "deterministic" else 0.75,
            is_ai_generated=True,
            expert_review_required=True,
            validation_method=finding.get("validation_method", "deterministic"),
        )

        db.add(obs)
        observations.append(obs)
        counter += 1

    db.commit()
    return observations
