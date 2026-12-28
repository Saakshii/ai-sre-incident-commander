from io import BytesIO

from sqlalchemy.orm import Session

from app.models.incident import Incident
from app.services.investigations import get_investigation
from app.services.timeline import list_timeline


def markdown_report(db: Session, incident: Incident) -> str:
    investigation = get_investigation(db, incident.id)
    timeline = list_timeline(db, incident.id)
    lines = [
        f"# Incident Report: {incident.title}",
        "",
        "## Summary",
        incident.description,
        "",
        f"- **Severity:** {incident.severity}",
        f"- **Status:** {incident.status}",
        f"- **Affected services:** {', '.join(incident.affected_services) or 'None identified'}",
        f"- **Created:** {incident.created_at.isoformat()}",
        "",
        "## Timeline",
    ]
    for entry in timeline:
        lines.append(f"- {entry.timestamp.isoformat()} — **{entry.event_type}:** {entry.message}")
    if not timeline:
        lines.append("- No timeline entries recorded.")

    lines.extend(["", "## Related alerts"])
    if incident.related_alert_ids:
        lines.extend(f"- {alert_id}" for alert_id in incident.related_alert_ids)
    else:
        lines.append("- No related alert IDs recorded.")

    lines.extend(["", "## Investigation findings"])
    if investigation:
        lines.append(investigation.summary)
        lines.extend(["", "### Root-cause hypotheses"])
        for hypothesis in investigation.hypotheses:
            lines.append(
                f"- **{hypothesis['title']}** — {hypothesis['evidence_strength']} evidence"
            )
            lines.append(f"  - {hypothesis['explanation']}")
        lines.extend(["", "### Recommended actions"])
        for recommendation in investigation.recommendations:
            lines.append(
                f"- {recommendation['action']} "
                f"(Risk: {recommendation['risk']}; Human approval required)"
            )
    else:
        lines.append("- No investigation has been run.")

    lines.extend([
        "",
        "## Resolution",
        incident.resolution_notes or "No resolution notes recorded.",
        "",
        "*Generated locally. Synthetic or incomplete evidence must be reviewed by a human.*",
    ])
    return "\n".join(lines)


def html_report(db: Session, incident: Incident) -> str:
    markdown = markdown_report(db, incident)
    escaped = (
        markdown.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "<br>")
    )
    return (
        "<html><head><meta charset='utf-8'><title>Incident Report</title>"
        "<style>body{font-family:Arial,sans-serif;max-width:900px;margin:40px auto;"
        "color:#152033}h1{border-bottom:2px solid #6d5ce7;padding-bottom:12px}"
        "br{line-height:1.6}</style></head><body>"
        f"<h1>Incident Report: {incident.title}</h1>{escaped}</body></html>"
    )


def pdf_report(db: Session, incident: Incident) -> bytes:
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

    buffer = BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = [
        Paragraph(f"Incident Report: {incident.title}", styles["Title"]),
        Spacer(1, 12),
        Paragraph(f"Severity: {incident.severity}", styles["Normal"]),
        Paragraph(f"Status: {incident.status}", styles["Normal"]),
        Paragraph(f"Affected services: {', '.join(incident.affected_services)}", styles["Normal"]),
        Spacer(1, 12),
        Paragraph(incident.description, styles["Normal"]),
        Spacer(1, 12),
    ]

    investigation = get_investigation(db, incident.id)
    if investigation:
        story.append(Paragraph("Investigation", styles["Heading2"]))
        story.append(Paragraph(investigation.summary, styles["Normal"]))
        story.append(Paragraph("Root-cause hypotheses", styles["Heading2"]))
        for hypothesis in investigation.hypotheses:
            story.append(
                Paragraph(
                    f"{hypothesis['title']} — {hypothesis['evidence_strength']} evidence",
                    styles["Normal"],
                )
            )
        story.append(Paragraph("Recommended actions", styles["Heading2"]))
        for recommendation in investigation.recommendations:
            story.append(
                Paragraph(
                    f"{recommendation['action']} (Risk: {recommendation['risk']}; Human approval required)",
                    styles["Normal"],
                )
            )

    story.append(Spacer(1, 12))
    story.append(
        Paragraph(
            f"Resolution: {incident.resolution_notes or 'No resolution notes recorded.'}",
            styles["Normal"],
        )
    )
    document.build(story)
    return buffer.getvalue()
