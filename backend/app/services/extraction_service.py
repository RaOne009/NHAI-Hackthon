"""
Structured information extraction from parsed document content.
Uses LLM for semantic extraction with strict evidence requirements.
"""
import json
import logging
from typing import Dict, Any, List, Optional
from app.services.llm_service import llm_service
from app.config import settings

logger = logging.getLogger(__name__)


# Schema definitions for each extraction target

PROJECT_INFO_SCHEMA = {
    "project_name": "string or null",
    "highway_number": "string or null",
    "project_length_km": "number or null",
    "chainage_start": "string or null",
    "chainage_end": "string or null",
    "states_covered": ["string"],
    "districts_covered": ["string"],
    "funding_source": "string or null",
    "estimated_cost_crore": "number or null",
    "page_reference": "page number where found or null",
}

ROAD_GEOMETRY_SCHEMA = {
    "carriageway_type": "string (e.g. 2-lane, 4-lane divided, 6-lane) or null",
    "lane_count": "number or null",
    "lane_width_m": "number or null",
    "total_road_width_m": "number or null",
    "design_speed_kmph": "number or null",
    "terrain_type": "string (plain/rolling/hilly/steep) or null",
    "pavement_type": "string (flexible/rigid/composite) or null",
    "median_width_m": "number or null",
    "shoulder_width_m": "number or null",
    "page_reference": "page number where found or null",
}

STRUCTURES_SCHEMA = {
    "structures": [
        {
            "structure_id": "unique identifier or serial number or null",
            "structure_type": "bridge/culvert/underpass/overpass/etc",
            "chainage": "chainage string as it appears in document or null",
            "span_arrangement": "string description of spans or null",
            "total_span_m": "number or null",
            "width_m": "number or null",
            "skew_angle_degrees": "number or null",
            "waterway_m": "number or null",
            "remarks": "string or null",
            "page_reference": "page number or null",
        }
    ]
}

BOQ_SCHEMA = {
    "items": [
        {
            "item_number": "string or null",
            "description": "string",
            "unit": "string or null",
            "quantity": "number or null",
            "rate": "number or null",
            "amount": "number or null",
            "page_reference": "page number or null",
        }
    ],
    "subtotals": [{"description": "string", "amount": "number or null"}],
    "grand_total": "number or null",
}

COST_ESTIMATE_SCHEMA = {
    "components": [
        {
            "component_name": "string",
            "amount_lakh": "number or null",
            "remarks": "string or null",
        }
    ],
    "total_project_cost_crore": "number or null",
    "base_year": "string or null",
    "page_reference": "page number or null",
}


async def extract_project_info(text: str, doc_name: str) -> Dict[str, Any]:
    if not settings.llm_configured:
        return {"_extraction": "skipped", "_reason": "LLM not configured"}
    try:
        result = await llm_service.extract_structured(
            text=text,
            schema_description="Basic project identification information",
            output_schema=PROJECT_INFO_SCHEMA,
            context=f"Document: {doc_name}",
        )
        result["_source_doc"] = doc_name
        return result
    except Exception as e:
        logger.error(f"Project info extraction failed: {e}")
        return {"_error": str(e), "_source_doc": doc_name}


async def extract_road_geometry(text: str, doc_name: str) -> Dict[str, Any]:
    if not settings.llm_configured:
        return {"_extraction": "skipped", "_reason": "LLM not configured"}
    try:
        result = await llm_service.extract_structured(
            text=text,
            schema_description="Road geometric design parameters",
            output_schema=ROAD_GEOMETRY_SCHEMA,
            context=f"Document: {doc_name}",
        )
        result["_source_doc"] = doc_name
        return result
    except Exception as e:
        logger.error(f"Road geometry extraction failed: {e}")
        return {"_error": str(e), "_source_doc": doc_name}


async def extract_structures(text: str, doc_name: str) -> Dict[str, Any]:
    if not settings.llm_configured:
        return {"structures": [], "_extraction": "skipped"}
    try:
        result = await llm_service.extract_structured(
            text=text,
            schema_description=(
                "All structures: bridges (major and minor), culverts, underpasses, "
                "overpasses, and other highway structures with their chainages and dimensions"
            ),
            output_schema=STRUCTURES_SCHEMA,
            context=f"Document: {doc_name}",
        )
        result["_source_doc"] = doc_name
        return result
    except Exception as e:
        logger.error(f"Structures extraction failed: {e}")
        return {"structures": [], "_error": str(e), "_source_doc": doc_name}


async def extract_boq(text: str, doc_name: str) -> Dict[str, Any]:
    if not settings.llm_configured:
        return {"items": [], "_extraction": "skipped"}
    try:
        result = await llm_service.extract_structured(
            text=text,
            schema_description=(
                "Bill of Quantities: all line items with item numbers, descriptions, "
                "units, quantities, rates, and amounts. Include subtotals and grand total."
            ),
            output_schema=BOQ_SCHEMA,
            context=f"Document: {doc_name}",
        )
        result["_source_doc"] = doc_name
        return result
    except Exception as e:
        logger.error(f"BOQ extraction failed: {e}")
        return {"items": [], "_error": str(e), "_source_doc": doc_name}


async def extract_cost_estimate(text: str, doc_name: str) -> Dict[str, Any]:
    if not settings.llm_configured:
        return {"components": [], "_extraction": "skipped"}
    try:
        result = await llm_service.extract_structured(
            text=text,
            schema_description=(
                "Project cost estimate with component-wise breakdown. "
                "Extract total project cost, component amounts, and base year."
            ),
            output_schema=COST_ESTIMATE_SCHEMA,
            context=f"Document: {doc_name}",
        )
        result["_source_doc"] = doc_name
        return result
    except Exception as e:
        logger.error(f"Cost estimate extraction failed: {e}")
        return {"components": [], "_error": str(e), "_source_doc": doc_name}


async def extract_all(
    extraction_result: Dict[str, Any],
    doc_name: str,
    document_type: str,
) -> Dict[str, Any]:
    """
    Run all relevant extractors for a document type.
    Returns consolidated structured data.
    """
    full_text = extraction_result.get("full_text", "")
    # Use first 12000 chars to stay within LLM context limits
    # For very long docs, use strategic sampling
    text_sample = _sample_text(full_text, max_chars=12000)

    output = {
        "document_name": doc_name,
        "document_type": document_type,
        "page_count": extraction_result.get("page_count", 0),
        "extraction_method": extraction_result.get("extraction_method", ""),
    }

    if document_type in ("dpr", "technical_schedule", "other", "supporting"):
        output["project_info"] = await extract_project_info(text_sample, doc_name)
        output["road_geometry"] = await extract_road_geometry(text_sample, doc_name)
        output["structures"] = await extract_structures(text_sample, doc_name)

    if document_type in ("boq",):
        output["boq"] = await extract_boq(text_sample, doc_name)

    if document_type in ("cost_estimate",):
        output["cost_estimate"] = await extract_cost_estimate(text_sample, doc_name)

    if document_type in ("dpr",):
        # DPR may contain cost estimates too
        output["cost_estimate"] = await extract_cost_estimate(text_sample, doc_name)

    return output


def _sample_text(text: str, max_chars: int = 12000) -> str:
    """
    For long documents, take text from start, middle, and end
    to maximize coverage of key sections.
    """
    if len(text) <= max_chars:
        return text
    third = max_chars // 3
    start = text[:third]
    mid_start = len(text) // 2 - third // 2
    middle = text[mid_start:mid_start + third]
    end = text[-third:]
    return f"{start}\n\n[... middle section ...]\n\n{middle}\n\n[... end section ...]\n\n{end}"
