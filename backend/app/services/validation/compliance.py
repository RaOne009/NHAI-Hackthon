"""
Technical compliance validation against IRC Codes, MoRTH Specifications, NHAI Circulars.
Reference documents must be uploaded to be used — no fabricated clause numbers.
"""
import logging
from typing import List, Dict, Any, Optional
from app.services.llm_service import llm_service
from app.config import settings

logger = logging.getLogger(__name__)


# Hardcoded minimum standards that are well-established in IRC codes
# These are used only as reference — if a reference document is uploaded,
# that document takes precedence.
IRC_KNOWN_MINIMUMS = {
    "nH_design_speed_plain_4lane": {
        "value": 100,
        "unit": "km/h",
        "clause": "IRC:SP:84-2014 Clause 4.1",
        "description": "Design speed for NH in plain terrain, 4-lane",
    },
    "nH_design_speed_plain_2lane": {
        "value": 100,
        "unit": "km/h",
        "clause": "IRC:73-1980 Table 1",
        "description": "Design speed for NH in plain terrain, 2-lane",
    },
    "min_lane_width_4lane": {
        "value": 3.5,
        "unit": "m",
        "clause": "IRC:86-1983 Clause 5.4",
        "description": "Minimum lane width for 4-lane highways",
    },
    "min_shoulder_width_4lane": {
        "value": 2.5,
        "unit": "m",
        "clause": "IRC:86-1983 Clause 5.6",
        "description": "Minimum shoulder width (paved) for 4-lane highways",
    },
    "min_median_width_4lane": {
        "value": 5.0,
        "unit": "m",
        "clause": "IRC:SP:84-2014 Clause 7.1",
        "description": "Minimum median width for 4-lane divided highway",
    },
}


def validate_design_speed(extracted_docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Check design speed against IRC minimums."""
    findings = []

    for doc in extracted_docs:
        geom = doc.get("road_geometry", {})
        design_speed = geom.get("design_speed_kmph")
        terrain = geom.get("terrain_type", "plain")
        lane_count = geom.get("lane_count")

        if design_speed is None:
            continue

        design_speed = float(design_speed)

        # Determine applicable standard
        if lane_count and float(lane_count) >= 4:
            std = IRC_KNOWN_MINIMUMS["nH_design_speed_plain_4lane"]
        else:
            std = IRC_KNOWN_MINIMUMS["nH_design_speed_plain_2lane"]

        if design_speed < std["value"]:
            findings.append({
                "type": "design_speed_below_minimum",
                "field": "design_speed_kmph",
                "severity": "critical",
                "values": {
                    doc["document_name"]: f"{design_speed} km/h",
                    "IRC minimum": f"{std['value']} km/h",
                },
                "applicable_clause": std["clause"],
                "clause_text": std["description"],
                "discrepancy": (
                    f"Design speed {design_speed} km/h is below IRC minimum "
                    f"of {std['value']} km/h ({std['clause']})"
                ),
                "source_docs": [doc["document_name"]],
            })

    return findings


def validate_lane_width(extracted_docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Check lane width against IRC minimums."""
    findings = []

    for doc in extracted_docs:
        geom = doc.get("road_geometry", {})
        lane_width = geom.get("lane_width_m")
        lane_count = geom.get("lane_count")

        if lane_width is None:
            continue

        lw = float(lane_width)

        if lane_count and float(lane_count) >= 4:
            std = IRC_KNOWN_MINIMUMS["min_lane_width_4lane"]
            if lw < std["value"]:
                findings.append({
                    "type": "lane_width_below_minimum",
                    "field": "lane_width_m",
                    "severity": "major",
                    "values": {
                        doc["document_name"]: f"{lw} m",
                        "IRC minimum": f"{std['value']} m",
                    },
                    "applicable_clause": std["clause"],
                    "clause_text": std["description"],
                    "discrepancy": (
                        f"Lane width {lw} m is below IRC minimum of "
                        f"{std['value']} m ({std['clause']})"
                    ),
                    "source_docs": [doc["document_name"]],
                })

    return findings


def validate_shoulder_width(extracted_docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Check shoulder width against IRC minimums."""
    findings = []

    for doc in extracted_docs:
        geom = doc.get("road_geometry", {})
        shoulder = geom.get("shoulder_width_m")
        lane_count = geom.get("lane_count")

        if shoulder is None:
            continue

        sw = float(shoulder)

        if lane_count and float(lane_count) >= 4:
            std = IRC_KNOWN_MINIMUMS["min_shoulder_width_4lane"]
            if sw < std["value"]:
                findings.append({
                    "type": "shoulder_width_below_minimum",
                    "field": "shoulder_width_m",
                    "severity": "major",
                    "values": {
                        doc["document_name"]: f"{sw} m",
                        "IRC minimum": f"{std['value']} m",
                    },
                    "applicable_clause": std["clause"],
                    "clause_text": std["description"],
                    "discrepancy": (
                        f"Shoulder width {sw} m is below IRC minimum of "
                        f"{std['value']} m ({std['clause']})"
                    ),
                    "source_docs": [doc["document_name"]],
                })

    return findings


async def validate_against_reference_docs(
    extracted_project_docs: List[Dict[str, Any]],
    reference_docs: List[Dict[str, Any]],  # IRC/MoRTH/NHAI docs
) -> List[Dict[str, Any]]:
    """
    Use LLM to check project parameters against uploaded reference documents.
    Only called when reference documents are available.
    """
    findings = []
    if not reference_docs or not settings.llm_configured:
        return findings

    for ref_doc in reference_docs:
        ref_text = ref_doc.get("full_text", "")[:6000]
        if not ref_text:
            continue

        for proj_doc in extracted_project_docs:
            geom = proj_doc.get("road_geometry", {})
            if not geom or geom.get("_error"):
                continue

            try:
                prompt = f"""You are a highway engineering reviewer.

Reference document: {ref_doc.get('document_name', 'Unknown')}
Reference text (excerpt):
{ref_text}

Project document: {proj_doc.get('document_name', 'Unknown')}
Extracted parameters:
{str(geom)[:2000]}

Task: Check if any project parameters violate requirements in the reference document.
For each violation found, provide:
1. The specific clause number from the reference document
2. The requirement from that clause
3. The project value that violates it
4. Severity (critical/major/minor)

If no violations found, return an empty list.
Respond ONLY with a JSON array of violation objects:
[{{"clause": "...", "requirement": "...", "project_value": "...", "severity": "..."}}]
Return [] if no violations."""

                response = await llm_service.complete(prompt, temperature=0.0)
                violations = response.parse_json()

                if isinstance(violations, list):
                    for v in violations:
                        if not v.get("clause") or not v.get("requirement"):
                            continue  # Skip if no real clause reference
                        findings.append({
                            "type": "reference_doc_violation",
                            "field": "compliance",
                            "severity": v.get("severity", "major"),
                            "applicable_clause": v.get("clause"),
                            "clause_source": ref_doc.get("document_name"),
                            "clause_text": v.get("requirement"),
                            "values": {proj_doc["document_name"]: v.get("project_value")},
                            "discrepancy": (
                                f"Clause {v.get('clause')} of {ref_doc.get('document_name')}: "
                                f"{v.get('requirement')} — Project value: {v.get('project_value')}"
                            ),
                            "source_docs": [proj_doc["document_name"], ref_doc.get("document_name")],
                        })
            except Exception as e:
                logger.error(f"Reference doc compliance check failed: {e}")

    return findings


def run_all_compliance_validations(extracted_docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    findings = []
    findings.extend(validate_design_speed(extracted_docs))
    findings.extend(validate_lane_width(extracted_docs))
    findings.extend(validate_shoulder_width(extracted_docs))
    return findings
