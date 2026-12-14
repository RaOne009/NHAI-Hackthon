"""
Cross-document validation: compare extracted values across DPR, technical schedules, drawings.
All comparisons are deterministic Python logic; LLM is used only for descriptions.
"""
import logging
from typing import List, Dict, Any, Optional, Tuple
from app.services.normalization import (
    parse_chainage, format_chainage, chainages_match,
    normalize_structure_type, convert_to_base_unit
)

logger = logging.getLogger(__name__)


def validate_project_length(extracted_docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Compare project lengths across documents.
    Returns list of discrepancy dicts.
    """
    findings = []
    lengths: Dict[str, Tuple[Optional[float], str]] = {}  # doc_name -> (km, raw)

    for doc in extracted_docs:
        project_info = doc.get("project_info", {})
        length = project_info.get("project_length_km")
        if length is not None:
            lengths[doc["document_name"]] = (float(length), f"{length} km")

    if len(lengths) < 2:
        return findings

    values = list(lengths.values())
    baseline_name = list(lengths.keys())[0]
    baseline_val = values[0][0]

    for doc_name, (val, raw) in list(lengths.items())[1:]:
        diff = abs(val - baseline_val)
        if diff > 0.1:  # More than 100m difference
            findings.append({
                "type": "project_length_mismatch",
                "field": "project_length_km",
                "severity": "major" if diff > 0.5 else "minor",
                "values": lengths,
                "discrepancy": f"Difference of {diff:.3f} km between {baseline_name} and {doc_name}",
                "source_docs": list(lengths.keys()),
            })
            break

    return findings


def validate_road_geometry(extracted_docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Compare road geometry parameters across documents."""
    findings = []
    geometry_by_doc: Dict[str, Dict] = {}

    for doc in extracted_docs:
        geom = doc.get("road_geometry", {})
        if geom and not geom.get("_error"):
            geometry_by_doc[doc["document_name"]] = geom

    if len(geometry_by_doc) < 2:
        return findings

    # Fields to compare
    comparable_fields = [
        ("lane_count", "Lane count", 0, "minor"),
        ("lane_width_m", "Lane width (m)", 0.1, "major"),
        ("total_road_width_m", "Total road width (m)", 0.5, "major"),
        ("design_speed_kmph", "Design speed (km/h)", 0, "major"),
        ("median_width_m", "Median width (m)", 0.1, "minor"),
        ("shoulder_width_m", "Shoulder width (m)", 0.1, "minor"),
    ]

    docs_list = list(geometry_by_doc.items())

    for field, label, tolerance, default_severity in comparable_fields:
        values = {}
        for doc_name, geom in docs_list:
            val = geom.get(field)
            if val is not None:
                values[doc_name] = float(val)

        if len(values) < 2:
            continue

        all_vals = list(values.values())
        min_val, max_val = min(all_vals), max(all_vals)
        diff = max_val - min_val

        if diff > tolerance:
            findings.append({
                "type": "geometry_mismatch",
                "field": field,
                "label": label,
                "severity": default_severity,
                "values": values,
                "discrepancy": f"{label} varies by {diff:.2f} across documents",
                "source_docs": list(values.keys()),
            })

    return findings


def validate_structures_cross_doc(extracted_docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Compare structures listed in DPR vs technical schedules.
    Check for missing structures and chainage discrepancies.
    """
    findings = []

    # Collect structures by document type
    dpr_structures = []
    schedule_structures = []

    for doc in extracted_docs:
        structures_data = doc.get("structures", {})
        structs = structures_data.get("structures", []) if isinstance(structures_data, dict) else []
        doc_type = doc.get("document_type", "")

        if doc_type == "dpr":
            dpr_structures = [(s, doc["document_name"]) for s in structs]
        elif doc_type == "technical_schedule":
            schedule_structures = [(s, doc["document_name"]) for s in structs]

    if not dpr_structures or not schedule_structures:
        # Can still check within available docs
        return findings

    # Build chainage lookup
    schedule_chainages = {}
    for struct, doc_name in schedule_structures:
        ch = struct.get("chainage")
        if ch:
            ch_m = parse_chainage(ch)
            if ch_m is not None:
                stype = normalize_structure_type(struct.get("structure_type", ""))
                schedule_chainages[ch_m] = {
                    "structure": struct,
                    "doc": doc_name,
                    "type": stype,
                }

    # Check DPR structures against schedule
    for struct, doc_name in dpr_structures:
        ch = struct.get("chainage")
        if not ch:
            continue
        ch_m = parse_chainage(ch)
        if ch_m is None:
            continue

        stype = normalize_structure_type(struct.get("structure_type", ""))

        # Look for matching structure in schedule (within 200m)
        matched = False
        for sch_m, sch_data in schedule_chainages.items():
            diff = abs(ch_m - sch_m)
            if diff <= 200 and sch_data["type"] == stype:
                matched = True
                # Check span dimensions if available
                dpr_span = struct.get("total_span_m")
                sch_span = sch_data["structure"].get("total_span_m")
                if dpr_span and sch_span:
                    span_diff = abs(float(dpr_span) - float(sch_span))
                    if span_diff > 1.0:
                        findings.append({
                            "type": "structure_dimension_mismatch",
                            "field": "total_span_m",
                            "severity": "major",
                            "chainage": ch,
                            "structure_type": stype,
                            "values": {
                                doc_name: dpr_span,
                                sch_data["doc"]: sch_span,
                            },
                            "discrepancy": (
                                f"{stype} at {ch}: DPR shows {dpr_span}m span, "
                                f"schedule shows {sch_span}m span"
                            ),
                            "source_docs": [doc_name, sch_data["doc"]],
                        })
                # Check chainage offset
                if diff > 50:
                    findings.append({
                        "type": "structure_chainage_offset",
                        "field": "chainage",
                        "severity": "minor",
                        "structure_type": stype,
                        "values": {
                            doc_name: ch,
                            sch_data["doc"]: format_chainage(sch_m),
                        },
                        "discrepancy": (
                            f"{stype}: DPR chainage {ch}, schedule chainage "
                            f"{format_chainage(sch_m)} (diff: {diff:.0f}m)"
                        ),
                        "source_docs": [doc_name, sch_data["doc"]],
                    })
                break

        if not matched:
            findings.append({
                "type": "structure_missing_in_schedule",
                "field": "structure",
                "severity": "major",
                "chainage": ch,
                "structure_type": stype,
                "values": {doc_name: f"{stype} at {ch}"},
                "discrepancy": (
                    f"{stype} at chainage {ch} present in DPR but not found in technical schedule"
                ),
                "source_docs": [doc_name],
            })

    return findings


def validate_cost_cross_doc(extracted_docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Compare total project costs across DPR and cost estimate documents."""
    findings = []
    costs: Dict[str, float] = {}

    for doc in extracted_docs:
        ce = doc.get("cost_estimate", {})
        if ce and not ce.get("_error"):
            total = ce.get("total_project_cost_crore")
            if total is not None:
                costs[doc["document_name"]] = float(total)

        pi = doc.get("project_info", {})
        if pi and not pi.get("_error"):
            total = pi.get("estimated_cost_crore")
            if total is not None and doc["document_name"] not in costs:
                costs[doc["document_name"]] = float(total)

    if len(costs) < 2:
        return findings

    vals = list(costs.values())
    max_v, min_v = max(vals), min(vals)
    diff_pct = (max_v - min_v) / min_v * 100 if min_v > 0 else 0

    if diff_pct > 5:
        severity = "critical" if diff_pct > 20 else "major"
        findings.append({
            "type": "cost_mismatch",
            "field": "total_project_cost_crore",
            "severity": severity,
            "values": costs,
            "discrepancy": (
                f"Project cost varies by {diff_pct:.1f}% across documents "
                f"(range: ₹{min_v:.2f} Cr to ₹{max_v:.2f} Cr)"
            ),
            "source_docs": list(costs.keys()),
        })

    return findings


def run_all_cross_document_validations(extracted_docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Run all cross-document validation checks and return all findings."""
    all_findings = []
    all_findings.extend(validate_project_length(extracted_docs))
    all_findings.extend(validate_road_geometry(extracted_docs))
    all_findings.extend(validate_structures_cross_doc(extracted_docs))
    all_findings.extend(validate_cost_cross_doc(extracted_docs))
    return all_findings
