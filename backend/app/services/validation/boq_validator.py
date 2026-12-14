"""
BOQ validation: recalculate quantities, verify totals, detect duplicates.
All arithmetic is deterministic Python — no LLM for calculations.
"""
import logging
from typing import List, Dict, Any, Optional, Tuple
from decimal import Decimal, ROUND_HALF_UP

logger = logging.getLogger(__name__)

AMOUNT_TOLERANCE = 0.01  # 1% tolerance for floating point rounding


def validate_boq(boq_data: Dict[str, Any], doc_name: str) -> List[Dict[str, Any]]:
    """
    Full BOQ validation for a single document.
    Returns list of findings.
    """
    findings = []
    items = boq_data.get("items", [])
    if not items:
        return findings

    # 1. Verify individual item amounts (rate × quantity)
    findings.extend(_validate_item_amounts(items, doc_name))

    # 2. Verify subtotals
    subtotals = boq_data.get("subtotals", [])
    findings.extend(_validate_subtotals(items, subtotals, doc_name))

    # 3. Verify grand total
    grand_total = boq_data.get("grand_total")
    findings.extend(_validate_grand_total(items, subtotals, grand_total, doc_name))

    # 4. Detect duplicate items
    findings.extend(_detect_duplicate_items(items, doc_name))

    # 5. Check for zero or negative quantities
    findings.extend(_check_invalid_quantities(items, doc_name))

    return findings


def _validate_item_amounts(items: List[Dict], doc_name: str) -> List[Dict[str, Any]]:
    findings = []
    for item in items:
        qty = item.get("quantity")
        rate = item.get("rate")
        stated_amount = item.get("amount")

        if qty is None or rate is None or stated_amount is None:
            continue

        try:
            calculated = float(qty) * float(rate)
            stated = float(stated_amount)
            diff = abs(calculated - stated)
            tolerance = max(abs(stated) * AMOUNT_TOLERANCE, 1.0)  # at least ₹1

            if diff > tolerance:
                findings.append({
                    "type": "boq_item_amount_error",
                    "field": "amount",
                    "severity": "major" if diff > stated * 0.05 else "minor",
                    "item_number": item.get("item_number", "?"),
                    "description": item.get("description", ""),
                    "values": {
                        "quantity": qty,
                        "rate": rate,
                        "calculated_amount": round(calculated, 2),
                        "stated_amount": stated,
                        "difference": round(diff, 2),
                    },
                    "discrepancy": (
                        f"Item {item.get('item_number', '?')} ({item.get('description', '')[:50]}): "
                        f"Qty {qty} × Rate {rate} = {calculated:.2f}, but stated {stated:.2f} "
                        f"(diff: {diff:.2f})"
                    ),
                    "source_docs": [doc_name],
                    "page_reference": item.get("page_reference"),
                })
        except (TypeError, ValueError) as e:
            logger.debug(f"BOQ item amount validation error: {e}")

    return findings


def _validate_subtotals(
    items: List[Dict], subtotals: List[Dict], doc_name: str
) -> List[Dict[str, Any]]:
    findings = []
    if not subtotals:
        return findings

    # Simple approach: sum all item amounts and compare with first subtotal
    # In real BOQ, items are grouped — this is a best-effort check
    total_items = sum(
        float(i.get("amount", 0) or 0)
        for i in items
        if i.get("amount") is not None
    )

    for sub in subtotals:
        stated = sub.get("amount")
        if stated is None:
            continue
        stated_f = float(stated)
        diff = abs(total_items - stated_f)
        if diff > stated_f * 0.02:  # More than 2% difference
            findings.append({
                "type": "boq_subtotal_error",
                "field": "subtotal",
                "severity": "major",
                "subtotal_description": sub.get("description", ""),
                "values": {
                    "sum_of_items": round(total_items, 2),
                    "stated_subtotal": stated_f,
                    "difference": round(diff, 2),
                },
                "discrepancy": (
                    f"Subtotal '{sub.get('description', '')}': "
                    f"Sum of items = {total_items:.2f}, stated = {stated_f:.2f} "
                    f"(diff: {diff:.2f})"
                ),
                "source_docs": [doc_name],
            })
            break  # Report first subtotal issue

    return findings


def _validate_grand_total(
    items: List[Dict],
    subtotals: List[Dict],
    grand_total: Optional[float],
    doc_name: str,
) -> List[Dict[str, Any]]:
    findings = []
    if grand_total is None:
        return findings

    # Sum all item amounts
    total = sum(
        float(i.get("amount", 0) or 0)
        for i in items
        if i.get("amount") is not None
    )

    gt = float(grand_total)
    diff = abs(total - gt)
    tolerance = gt * 0.03  # 3% tolerance

    if diff > tolerance and diff > 100:
        findings.append({
            "type": "boq_grand_total_error",
            "field": "grand_total",
            "severity": "critical" if diff > gt * 0.1 else "major",
            "values": {
                "sum_of_items": round(total, 2),
                "stated_grand_total": gt,
                "difference": round(diff, 2),
                "difference_pct": round(diff / gt * 100, 1) if gt else None,
            },
            "discrepancy": (
                f"BOQ grand total: Sum of line items = {total:.2f}, "
                f"stated grand total = {gt:.2f} (difference: {diff:.2f}, {diff/gt*100:.1f}%)"
            ),
            "source_docs": [doc_name],
        })

    return findings


def _detect_duplicate_items(items: List[Dict], doc_name: str) -> List[Dict[str, Any]]:
    findings = []
    seen: Dict[str, int] = {}

    for i, item in enumerate(items):
        item_num = str(item.get("item_number", "")).strip()
        desc = str(item.get("description", "")).strip().lower()[:80]
        key = f"{item_num}|{desc}"

        if key and key != "|":
            if key in seen:
                findings.append({
                    "type": "boq_duplicate_item",
                    "field": "item_number",
                    "severity": "major",
                    "item_number": item_num,
                    "description": item.get("description", ""),
                    "discrepancy": (
                        f"Duplicate BOQ item: '{item_num} - {item.get('description', '')}' "
                        f"appears at lines {seen[key]+1} and {i+1}"
                    ),
                    "source_docs": [doc_name],
                })
            else:
                seen[key] = i

    return findings


def _check_invalid_quantities(items: List[Dict], doc_name: str) -> List[Dict[str, Any]]:
    findings = []
    for item in items:
        qty = item.get("quantity")
        if qty is not None:
            try:
                if float(qty) <= 0:
                    findings.append({
                        "type": "boq_invalid_quantity",
                        "field": "quantity",
                        "severity": "minor",
                        "item_number": item.get("item_number", "?"),
                        "description": item.get("description", ""),
                        "values": {"quantity": qty},
                        "discrepancy": (
                            f"Item {item.get('item_number', '?')}: "
                            f"Zero or negative quantity ({qty})"
                        ),
                        "source_docs": [doc_name],
                    })
            except (TypeError, ValueError):
                pass

    return findings


def compare_boq_with_schedule(
    boq_data: Dict[str, Any],
    schedule_structures: List[Dict[str, Any]],
    boq_doc: str,
    schedule_doc: str,
) -> List[Dict[str, Any]]:
    """
    Compare BOQ structure items against technical schedule quantities.
    """
    findings = []
    # This requires structure-specific BOQ items to be identified
    # Compare bridge/culvert counts
    boq_items = boq_data.get("items", [])

    # Count structure items in BOQ
    boq_bridge_count = sum(
        1 for item in boq_items
        if any(kw in str(item.get("description", "")).lower()
               for kw in ["bridge", "culvert", "underpass"])
    )
    schedule_structure_count = len(schedule_structures)

    if boq_bridge_count > 0 and schedule_structure_count > 0:
        ratio = boq_bridge_count / schedule_structure_count
        if ratio < 0.5 or ratio > 2:
            findings.append({
                "type": "boq_schedule_structure_count_mismatch",
                "field": "structure_count",
                "severity": "advisory",
                "values": {
                    boq_doc: f"{boq_bridge_count} structure BOQ items",
                    schedule_doc: f"{schedule_structure_count} structures",
                },
                "discrepancy": (
                    f"BOQ has {boq_bridge_count} structure-related items but "
                    f"technical schedule lists {schedule_structure_count} structures. "
                    "Manual review recommended."
                ),
                "source_docs": [boq_doc, schedule_doc],
            })

    return findings
