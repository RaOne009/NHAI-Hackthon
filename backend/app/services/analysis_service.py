"""
Project-level analysis orchestration.
Runs all validation engines across all documents in a project.
"""
import logging
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from app.models.project import Project, ProjectStatus
from app.models.document import Document, DocumentStatus, DocumentType
from app.models.observation import Observation
from app.services.document_service import load_structured_data, load_extraction_data
from app.services.validation.cross_document import run_all_cross_document_validations
from app.services.validation.boq_validator import validate_boq
from app.services.validation.completeness import run_all_completeness_validations
from app.services.validation.compliance import run_all_compliance_validations, validate_against_reference_docs
from app.services.observation_service import findings_to_observations

logger = logging.getLogger(__name__)


async def run_project_analysis(project_id: str, db: Session) -> Dict[str, Any]:
    """
    Full analysis pipeline for a project.
    Returns summary of observations generated.
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise ValueError(f"Project {project_id} not found")

    # Load all analyzed documents
    documents = (
        db.query(Document)
        .filter(
            Document.project_id == project_id,
            Document.status == DocumentStatus.ANALYZED,
        )
        .all()
    )

    if not documents:
        return {"error": "No analyzed documents found for this project"}

    # Clear existing observations
    db.query(Observation).filter(Observation.project_id == project_id).delete()
    db.commit()

    # Load structured data for each doc
    extracted_docs: List[Dict[str, Any]] = []
    reference_docs: List[Dict[str, Any]] = []

    for doc in documents:
        structured = load_structured_data(doc)
        raw = load_extraction_data(doc)

        if not structured:
            logger.warning(f"No structured data for {doc.original_filename}")
            continue

        entry = {**structured}
        entry["document_name"] = doc.original_filename
        entry["document_type"] = doc.document_type.value
        entry["document_id"] = doc.id

        # Attach raw text for reference doc compliance checks
        if raw:
            entry["full_text"] = raw.get("full_text", "")

        ref_types = {DocumentType.IRC_CODE, DocumentType.MORTH_SPEC, DocumentType.NHAI_CIRCULAR}
        if doc.document_type in ref_types:
            reference_docs.append(entry)
        else:
            extracted_docs.append(entry)

    if not extracted_docs:
        return {"error": "No usable document data available for analysis"}

    # Run all validation engines
    all_findings: List[Dict[str, Any]] = []

    # 1. Cross-document validation
    cross_doc_findings = run_all_cross_document_validations(extracted_docs)
    for f in cross_doc_findings:
        f["validation_method"] = "deterministic"
    all_findings.extend(cross_doc_findings)
    logger.info(f"Cross-document: {len(cross_doc_findings)} findings")

    # 2. BOQ validation (per document)
    for doc_data in extracted_docs:
        boq = doc_data.get("boq")
        if boq and not boq.get("_error"):
            boq_findings = validate_boq(boq, doc_data["document_name"])
            for f in boq_findings:
                f["validation_method"] = "deterministic"
            all_findings.extend(boq_findings)
            logger.info(f"BOQ ({doc_data['document_name']}): {len(boq_findings)} findings")

    # 3. Completeness validation
    completeness_findings = run_all_completeness_validations(extracted_docs)
    for f in completeness_findings:
        f["validation_method"] = "deterministic"
    all_findings.extend(completeness_findings)
    logger.info(f"Completeness: {len(completeness_findings)} findings")

    # 4. Technical compliance (IRC)
    compliance_findings = run_all_compliance_validations(extracted_docs)
    for f in compliance_findings:
        f["validation_method"] = "deterministic"
    all_findings.extend(compliance_findings)
    logger.info(f"Compliance: {len(compliance_findings)} findings")

    # 5. Reference document compliance (LLM-assisted, only if ref docs present)
    if reference_docs:
        try:
            ref_findings = await validate_against_reference_docs(extracted_docs, reference_docs)
            for f in ref_findings:
                f["validation_method"] = "llm"
            all_findings.extend(ref_findings)
            logger.info(f"Reference doc compliance: {len(ref_findings)} findings")
        except Exception as e:
            logger.error(f"Reference doc compliance failed: {e}")

    # Convert findings to observations
    observations = await findings_to_observations(
        findings=all_findings,
        project_id=project_id,
        db=db,
        use_llm_descriptions=True,
    )

    # Update project status
    project.status = ProjectStatus.ANALYZED
    db.commit()

    # Build summary
    from collections import Counter
    sev_counts = Counter(obs.severity.value for obs in observations)
    cat_counts = Counter(obs.category.value for obs in observations)

    summary = {
        "total_observations": len(observations),
        "critical": sev_counts.get("critical", 0),
        "major": sev_counts.get("major", 0),
        "minor": sev_counts.get("minor", 0),
        "advisory": sev_counts.get("advisory", 0),
        "by_category": dict(cat_counts),
        "documents_analyzed": len(extracted_docs),
        "reference_docs_used": len(reference_docs),
    }

    logger.info(f"Project analysis complete: {len(observations)} observations generated")
    return summary
