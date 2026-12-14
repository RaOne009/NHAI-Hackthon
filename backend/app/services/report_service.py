"""
Report generation: PDF, Excel, JSON.
"""
import os
import json
import logging
from datetime import datetime
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from app.config import settings
from app.models.observation import Observation, ObservationSeverity
from app.models.project import Project
from app.models.document import Document

logger = logging.getLogger(__name__)

SEVERITY_COLORS = {
    "critical": (220, 50, 50),
    "major": (230, 115, 20),
    "minor": (230, 185, 20),
    "advisory": (70, 130, 180),
}


def generate_json_report(project: Project, observations: List[Observation]) -> str:
    """Generate JSON report and return file path."""
    data = {
        "report_type": "NHAI DPR Validation Report",
        "generated_at": datetime.utcnow().isoformat(),
        "ai_disclaimer": (
            "All findings are AI-generated and subject to human expert review. "
            "NHAI engineers must verify all observations before action."
        ),
        "project": {
            "id": project.id,
            "name": project.name,
            "highway_number": project.highway_number,
            "chainage": f"{project.chainage_start} to {project.chainage_end}",
            "state": project.state,
        },
        "summary": {
            "total": len(observations),
            "critical": sum(1 for o in observations if o.severity == ObservationSeverity.CRITICAL),
            "major": sum(1 for o in observations if o.severity == ObservationSeverity.MAJOR),
            "minor": sum(1 for o in observations if o.severity == ObservationSeverity.MINOR),
            "advisory": sum(1 for o in observations if o.severity == ObservationSeverity.ADVISORY),
        },
        "observations": [
            {
                "id": obs.observation_number,
                "category": obs.category.value,
                "severity": obs.severity.value,
                "title": obs.title,
                "description": obs.description,
                "status": obs.status.value,
                "source_documents": obs.source_documents,
                "extracted_values": obs.extracted_values,
                "discrepancy": obs.discrepancy,
                "applicable_clause": obs.applicable_clause,
                "clause_text": obs.clause_text,
                "recommended_action": obs.recommended_action,
                "confidence": obs.confidence,
                "expert_review_required": obs.expert_review_required,
                "validation_method": obs.validation_method,
            }
            for obs in observations
        ],
    }

    filename = f"report_{project.id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
    path = os.path.join(settings.reports_dir, filename)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return path


def generate_excel_report(project: Project, observations: List[Observation]) -> str:
    """Generate Excel report with summary and details sheets."""
    import xlsxwriter

    filename = f"report_{project.id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.xlsx"
    path = os.path.join(settings.reports_dir, filename)

    wb = xlsxwriter.Workbook(path)

    # Formats
    header_fmt = wb.add_format({"bold": True, "bg_color": "#003087", "font_color": "white", "border": 1})
    critical_fmt = wb.add_format({"bg_color": "#FFCCCC", "border": 1})
    major_fmt = wb.add_format({"bg_color": "#FFE5CC", "border": 1})
    minor_fmt = wb.add_format({"bg_color": "#FFFACC", "border": 1})
    advisory_fmt = wb.add_format({"bg_color": "#CCE5FF", "border": 1})
    normal_fmt = wb.add_format({"border": 1, "text_wrap": True})
    title_fmt = wb.add_format({"bold": True, "font_size": 14, "font_color": "#003087"})

    sev_fmt_map = {
        "critical": critical_fmt,
        "major": major_fmt,
        "minor": minor_fmt,
        "advisory": advisory_fmt,
    }

    # ── Summary Sheet ────────────────────────────────────────────────────────
    ws = wb.add_worksheet("Summary")
    ws.write(0, 0, "NHAI DPR Validation Report", title_fmt)
    ws.write(1, 0, f"Project: {project.name}")
    ws.write(2, 0, f"Highway: {project.highway_number or 'N/A'}")
    ws.write(3, 0, f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}")
    ws.write(4, 0, "⚠ AI-generated findings — expert review required", wb.add_format({"italic": True, "font_color": "red"}))

    ws.write(6, 0, "Severity", header_fmt)
    ws.write(6, 1, "Count", header_fmt)
    severities = ["critical", "major", "minor", "advisory"]
    counts = {s: sum(1 for o in observations if o.severity.value == s) for s in severities}
    for i, sev in enumerate(severities):
        fmt = sev_fmt_map[sev]
        ws.write(7 + i, 0, sev.upper(), fmt)
        ws.write(7 + i, 1, counts[sev], fmt)
    ws.write(11, 0, "TOTAL", header_fmt)
    ws.write(11, 1, len(observations), header_fmt)
    ws.set_column(0, 1, 20)

    # ── Observations Sheet ───────────────────────────────────────────────────
    wo = wb.add_worksheet("Observations")
    headers = [
        "Obs ID", "Category", "Severity", "Title", "Description",
        "Source Documents", "Extracted Values", "Discrepancy",
        "Applicable Clause", "Recommended Action", "Status",
        "Confidence", "Validation Method",
    ]
    for col, h in enumerate(headers):
        wo.write(0, col, h, header_fmt)
    wo.set_row(0, 20)

    for row, obs in enumerate(observations, 1):
        fmt = sev_fmt_map.get(obs.severity.value, normal_fmt)
        vals = [
            obs.observation_number or "",
            obs.category.value,
            obs.severity.value.upper(),
            obs.title,
            obs.description,
            ", ".join(d.get("document_name", "") for d in (obs.source_documents or [])),
            json.dumps(obs.extracted_values or {}, ensure_ascii=False)[:500],
            obs.discrepancy or "",
            obs.applicable_clause or "",
            obs.recommended_action or "",
            obs.status.value,
            str(obs.confidence or ""),
            obs.validation_method or "",
        ]
        for col, val in enumerate(vals):
            wo.write(row, col, val, fmt)

    col_widths = [10, 20, 12, 40, 60, 40, 40, 50, 25, 50, 15, 10, 15]
    for i, w in enumerate(col_widths):
        wo.set_column(i, i, w)

    wb.close()
    return path


def generate_pdf_report(project: Project, observations: List[Observation]) -> str:
    """Generate a formatted PDF report."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
    )
    from reportlab.lib.enums import TA_CENTER, TA_LEFT

    filename = f"report_{project.id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.pdf"
    path = os.path.join(settings.reports_dir, filename)

    doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=2*cm, rightMargin=2*cm,
                             topMargin=2.5*cm, bottomMargin=2*cm)
    styles = getSampleStyleSheet()

    nhai_blue = colors.Color(0, 0.188, 0.529)
    nhai_orange = colors.Color(0.98, 0.49, 0.08)

    title_style = ParagraphStyle("Title", parent=styles["Title"], textColor=nhai_blue,
                                  fontSize=16, spaceAfter=6)
    h2_style = ParagraphStyle("H2", parent=styles["Heading2"], textColor=nhai_blue, fontSize=12)
    normal = styles["Normal"]
    small = ParagraphStyle("Small", parent=normal, fontSize=8)
    disclaimer = ParagraphStyle("Disclaimer", parent=normal, fontSize=9,
                                 textColor=colors.red, spaceAfter=12)

    sev_colors = {
        "critical": colors.Color(0.86, 0.19, 0.19),
        "major": colors.Color(0.90, 0.45, 0.08),
        "minor": colors.Color(0.90, 0.72, 0.08),
        "advisory": colors.Color(0.27, 0.51, 0.71),
    }

    story = []

    # Header
    story.append(Paragraph("NHAI DPR AI Validation Report", title_style))
    story.append(HRFlowable(width="100%", thickness=2, color=nhai_orange))
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph(
        f"<b>Project:</b> {project.name} | <b>Highway:</b> {project.highway_number or 'N/A'} | "
        f"<b>State:</b> {project.state or 'N/A'}", normal
    ))
    story.append(Paragraph(
        f"<b>Generated:</b> {datetime.utcnow().strftime('%d %b %Y, %H:%M UTC')}", normal
    ))
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph(
        "⚠ DISCLAIMER: All observations are AI-generated and subject to mandatory human expert review. "
        "NHAI engineers must independently verify all findings before any action is taken.",
        disclaimer,
    ))

    # Summary table
    story.append(Paragraph("Validation Summary", h2_style))
    severities = ["critical", "major", "minor", "advisory"]
    counts = {s: sum(1 for o in observations if o.severity.value == s) for s in severities}
    table_data = [["Severity", "Count"]] + [
        [sev.upper(), str(counts[sev])] for sev in severities
    ] + [["TOTAL", str(len(observations))]]

    t = Table(table_data, colWidths=[8*cm, 4*cm])
    table_styles = [
        ("BACKGROUND", (0, 0), (-1, 0), nhai_blue),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (1, 0), (1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (-1, -1), (-1, -1), nhai_blue),
        ("TEXTCOLOR", (-1, -1), (-1, -1), colors.white),
        ("FONTNAME", (-1, -1), (-1, -1), "Helvetica-Bold"),
    ]
    for i, sev in enumerate(severities, 1):
        rc, gc, bc = SEVERITY_COLORS[sev]
        table_styles.append(("BACKGROUND", (0, i), (-1, i), colors.Color(rc/255, gc/255, bc/255, 0.3)))
    t.setStyle(TableStyle(table_styles))
    story.append(t)
    story.append(Spacer(1, 0.5*cm))

    # Observations
    story.append(Paragraph("Observations", h2_style))
    story.append(HRFlowable(width="100%", thickness=1, color=nhai_blue))

    for obs in observations:
        sev_color = sev_colors.get(obs.severity.value, colors.grey)
        story.append(Spacer(1, 0.3*cm))

        # Observation header
        hdr_data = [[
            Paragraph(f"<b>{obs.observation_number}</b>", ParagraphStyle("", parent=normal, textColor=colors.white)),
            Paragraph(f"<b>{obs.severity.value.upper()}</b>", ParagraphStyle("", parent=normal, textColor=colors.white)),
            Paragraph(f"<b>{obs.category.value.replace('_', ' ').title()}</b>",
                      ParagraphStyle("", parent=normal, textColor=colors.white)),
        ]]
        hdr_t = Table(hdr_data, colWidths=[3*cm, 3*cm, 11*cm])
        hdr_t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), sev_color),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(hdr_t)

        story.append(Paragraph(f"<b>{obs.title}</b>", ParagraphStyle("ObsTitle", parent=normal, fontSize=10, spaceAfter=4)))
        story.append(Paragraph(obs.description or "", small))

        if obs.extracted_values:
            ev_text = " | ".join(f"{k}: {v}" for k, v in obs.extracted_values.items())
            story.append(Paragraph(f"<b>Values:</b> {ev_text}", small))

        if obs.applicable_clause:
            story.append(Paragraph(f"<b>Clause:</b> {obs.applicable_clause}", small))

        if obs.recommended_action:
            story.append(Paragraph(f"<b>Action:</b> {obs.recommended_action}", small))

    doc.build(story)
    return path
