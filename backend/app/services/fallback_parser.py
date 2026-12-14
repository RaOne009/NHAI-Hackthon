"""
Fallback document parser using PyMuPDF, pdfplumber, python-docx, openpyxl.
Produces the same normalized output structure as Azure DI.
"""
import logging
import os
import json
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

logger = logging.getLogger(__name__)


NORMALIZED_PAGE = {
    "page_number": 0,
    "text": "",
    "tables": [],
    "images": [],
    "extraction_method": "",
    "confidence": None,
}


def normalize_page(
    page_number: int,
    text: str,
    tables: List[Any],
    method: str,
    confidence: Optional[float] = None,
) -> Dict[str, Any]:
    return {
        "page_number": page_number,
        "text": text.strip() if text else "",
        "tables": tables or [],
        "images": [],
        "extraction_method": method,
        "confidence": confidence,
    }


# ─── PDF via PyMuPDF ────────────────────────────────────────────────────────

def parse_pdf_pymupdf(file_path: str) -> Dict[str, Any]:
    import fitz  # PyMuPDF

    pages = []
    doc = fitz.open(file_path)
    try:
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text")
            # Extract tables via dict blocks
            tables = _extract_tables_pymupdf(page)
            pages.append(normalize_page(page_num + 1, text, tables, "pymupdf", confidence=0.80))
    finally:
        doc.close()

    return _build_result(pages, "pymupdf", file_path)


def _extract_tables_pymupdf(page) -> List[Dict[str, Any]]:
    """Best-effort table extraction from PyMuPDF blocks."""
    tables = []
    try:
        tab = page.find_tables()
        if tab and tab.tables:
            for t in tab.tables:
                rows = t.extract()
                if rows:
                    tables.append({
                        "row_count": len(rows),
                        "col_count": len(rows[0]) if rows else 0,
                        "cells": rows,
                    })
    except Exception as e:
        logger.debug(f"PyMuPDF table extraction: {e}")
    return tables


# ─── PDF via pdfplumber ──────────────────────────────────────────────────────

def parse_pdf_pdfplumber(file_path: str) -> Dict[str, Any]:
    import pdfplumber

    pages = []
    with pdfplumber.open(file_path) as pdf:
        for page_num, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            raw_tables = page.extract_tables() or []
            tables = []
            for t in raw_tables:
                tables.append({
                    "row_count": len(t),
                    "col_count": len(t[0]) if t else 0,
                    "cells": t,
                })
            pages.append(normalize_page(page_num + 1, text, tables, "pdfplumber", confidence=0.75))

    return _build_result(pages, "pdfplumber", file_path)


# ─── Word document ───────────────────────────────────────────────────────────

def parse_docx(file_path: str) -> Dict[str, Any]:
    from docx import Document
    from docx.oxml.ns import qn

    doc = Document(file_path)
    full_text = []
    tables = []

    for para in doc.paragraphs:
        if para.text.strip():
            full_text.append(para.text)

    for tbl in doc.tables:
        rows = []
        for row in tbl.rows:
            rows.append([cell.text.strip() for cell in row.cells])
        tables.append({
            "row_count": len(rows),
            "col_count": len(rows[0]) if rows else 0,
            "cells": rows,
        })

    text = "\n".join(full_text)
    page = normalize_page(1, text, tables, "python_docx", confidence=0.90)
    return _build_result([page], "python_docx", file_path)


# ─── Excel ──────────────────────────────────────────────────────────────────

def parse_excel(file_path: str) -> Dict[str, Any]:
    import openpyxl

    wb = openpyxl.load_workbook(file_path, data_only=True)
    pages = []

    for sheet_num, sheet_name in enumerate(wb.sheetnames):
        ws = wb[sheet_name]
        rows = []
        text_lines = []

        for row in ws.iter_rows(values_only=True):
            row_vals = [str(v) if v is not None else "" for v in row]
            if any(v.strip() for v in row_vals):
                rows.append(row_vals)
                text_lines.append(" | ".join(v for v in row_vals if v.strip()))

        tables = []
        if rows:
            tables.append({
                "sheet_name": sheet_name,
                "row_count": len(rows),
                "col_count": max(len(r) for r in rows) if rows else 0,
                "cells": rows,
            })

        text = f"Sheet: {sheet_name}\n" + "\n".join(text_lines)
        pages.append(normalize_page(sheet_num + 1, text, tables, "openpyxl", confidence=0.95))

    return _build_result(pages, "openpyxl", file_path)


def parse_csv(file_path: str) -> Dict[str, Any]:
    import pandas as pd

    df = pd.read_csv(file_path)
    rows = [df.columns.tolist()] + df.values.tolist()
    rows_str = [[str(c) for c in row] for row in rows]
    text = df.to_string()
    table = {
        "row_count": len(rows_str),
        "col_count": len(rows_str[0]) if rows_str else 0,
        "cells": rows_str,
    }
    page = normalize_page(1, text, [table], "pandas_csv", confidence=0.95)
    return _build_result([page], "pandas_csv", file_path)


# ─── OCR fallback ───────────────────────────────────────────────────────────

def parse_with_ocr(file_path: str) -> Dict[str, Any]:
    """Use Tesseract OCR on PDF pages via PIL."""
    import fitz
    import pytesseract
    from PIL import Image
    import io

    pages = []
    doc = fitz.open(file_path)
    try:
        for page_num in range(len(doc)):
            page = doc[page_num]
            mat = fitz.Matrix(2.0, 2.0)  # 2x zoom for better OCR
            clip = page.get_pixmap(matrix=mat)
            img_bytes = clip.tobytes("png")
            img = Image.open(io.BytesIO(img_bytes))
            text = pytesseract.image_to_string(img)
            pages.append(normalize_page(page_num + 1, text, [], "ocr_tesseract", confidence=0.60))
    finally:
        doc.close()

    return _build_result(pages, "ocr_tesseract", file_path)


# ─── Dispatcher ─────────────────────────────────────────────────────────────

def parse_document(file_path: str) -> Dict[str, Any]:
    """
    Auto-dispatch to the right parser based on file extension.
    Falls back through multiple strategies on failure.
    Returns normalized extraction result.
    """
    ext = Path(file_path).suffix.lower()

    if ext == ".pdf":
        # Try PyMuPDF first (fastest), then pdfplumber, then OCR
        for strategy in [parse_pdf_pymupdf, parse_pdf_pdfplumber, parse_with_ocr]:
            try:
                result = strategy(file_path)
                total_text = sum(len(p["text"]) for p in result["pages"])
                if total_text > 50:  # Got meaningful text
                    return result
                logger.info(f"{strategy.__name__} yielded minimal text, trying next strategy")
            except Exception as e:
                logger.warning(f"{strategy.__name__} failed: {e}")
        return _empty_result(file_path, "failed_pdf")

    elif ext in (".docx", ".doc"):
        try:
            return parse_docx(file_path)
        except Exception as e:
            logger.error(f"DOCX parsing failed: {e}")
            return _empty_result(file_path, "failed_docx")

    elif ext in (".xlsx", ".xls"):
        try:
            return parse_excel(file_path)
        except Exception as e:
            logger.error(f"Excel parsing failed: {e}")
            return _empty_result(file_path, "failed_excel")

    elif ext == ".csv":
        try:
            return parse_csv(file_path)
        except Exception as e:
            logger.error(f"CSV parsing failed: {e}")
            return _empty_result(file_path, "failed_csv")

    else:
        logger.warning(f"Unsupported file type: {ext}")
        return _empty_result(file_path, "unsupported")


def _build_result(pages: List[Dict], method: str, file_path: str) -> Dict[str, Any]:
    all_text = "\n\n".join(p["text"] for p in pages)
    all_tables = []
    for p in pages:
        for t in p.get("tables", []):
            t["page_number"] = p["page_number"]
            all_tables.append(t)

    confidences = [p["confidence"] for p in pages if p.get("confidence") is not None]
    avg_confidence = sum(confidences) / len(confidences) if confidences else None

    return {
        "pages": pages,
        "page_count": len(pages),
        "full_text": all_text,
        "tables": all_tables,
        "extraction_method": method,
        "confidence": avg_confidence,
        "file_path": file_path,
    }


def _empty_result(file_path: str, method: str) -> Dict[str, Any]:
    return {
        "pages": [],
        "page_count": 0,
        "full_text": "",
        "tables": [],
        "extraction_method": method,
        "confidence": 0.0,
        "file_path": file_path,
    }
