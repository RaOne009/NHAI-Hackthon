"""
Azure Document Intelligence extraction service.
Automatically falls back to Python-based parsing if Azure DI is unavailable,
not configured, or returns insufficient content.
"""
import logging
from typing import Dict, Any, Optional
from app.config import settings
from app.services.fallback_parser import parse_document, normalize_page, _build_result

logger = logging.getLogger(__name__)


async def extract_document(file_path: str) -> Dict[str, Any]:
    """
    Primary extraction entry point.
    Tries Azure DI first; falls back to Python parsers automatically.
    Always returns a normalized result dict.
    """
    if settings.azure_di_configured:
        try:
            result = await _extract_azure_di(file_path)
            # Validate result has usable content
            total_text = sum(len(p["text"]) for p in result.get("pages", []))
            if total_text > 100:
                logger.info(f"Azure DI extraction succeeded for {file_path} ({total_text} chars)")
                return result
            else:
                logger.warning("Azure DI returned minimal content, falling back to Python parser")
        except Exception as e:
            logger.warning(f"Azure DI failed ({e}), falling back to Python parser")
    else:
        logger.info("Azure DI not configured, using Python fallback parser")

    return parse_document(file_path)


async def _extract_azure_di(file_path: str) -> Dict[str, Any]:
    """Call Azure Document Intelligence Read API."""
    from azure.ai.documentintelligence import DocumentIntelligenceClient
    from azure.ai.documentintelligence.models import AnalyzeDocumentRequest
    from azure.core.credentials import AzureKeyCredential
    import asyncio

    endpoint = settings.azure_document_intelligence_endpoint
    key = settings.azure_document_intelligence_key

    client = DocumentIntelligenceClient(
        endpoint=endpoint,
        credential=AzureKeyCredential(key),
    )

    with open(file_path, "rb") as f:
        file_bytes = f.read()

    # Azure DI is synchronous SDK; run in thread pool
    loop = asyncio.get_event_loop()
    poller = await loop.run_in_executor(
        None,
        lambda: client.begin_analyze_document(
            "prebuilt-layout",
            body=file_bytes,
            content_type="application/octet-stream",
        ),
    )
    result = await loop.run_in_executor(None, poller.result)

    return _normalize_azure_di_result(result)


def _normalize_azure_di_result(result) -> Dict[str, Any]:
    """Convert Azure DI result to our normalized page structure."""
    pages_by_num: Dict[int, Dict[str, Any]] = {}

    # Extract text by page
    if result.pages:
        for page in result.pages:
            page_num = page.page_number
            lines = page.lines or []
            text = "\n".join(line.content for line in lines if line.content)
            pages_by_num[page_num] = normalize_page(
                page_number=page_num,
                text=text,
                tables=[],
                method="azure_di",
                confidence=0.95,
            )

    # Extract tables
    if result.tables:
        for table in result.tables:
            # Determine which page this table belongs to
            page_num = 1
            if table.bounding_regions:
                page_num = table.bounding_regions[0].page_number

            rows: Dict[int, Dict[int, str]] = {}
            for cell in table.cells:
                r, c = cell.row_index, cell.column_index
                if r not in rows:
                    rows[r] = {}
                rows[r][c] = cell.content or ""

            max_row = max(rows.keys()) + 1 if rows else 0
            max_col = max(c for row in rows.values() for c in row.keys()) + 1 if rows else 0
            cell_grid = [
                [rows.get(r, {}).get(c, "") for c in range(max_col)]
                for r in range(max_row)
            ]

            table_dict = {
                "row_count": max_row,
                "col_count": max_col,
                "cells": cell_grid,
                "page_number": page_num,
            }

            if page_num in pages_by_num:
                pages_by_num[page_num]["tables"].append(table_dict)
            else:
                pages_by_num[page_num] = normalize_page(page_num, "", [table_dict], "azure_di", 0.95)

    pages = [pages_by_num[k] for k in sorted(pages_by_num.keys())]
    return _build_result(pages, "azure_di", "")
