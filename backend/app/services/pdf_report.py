"""PDF exports. Figures come straight from stored records; nothing is scored or certified."""
import io
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Image as PdfImage
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from backend.app.core.clock import local, zone_name
from backend.app.services.otp_service import utcnow
from backend.app.services import storage
from backend.app.services.safety import CATALOG, SEVERITIES

INK, MUTED, LINE, ACCENT = (colors.HexColor(c) for c in ("#1c2733", "#51606f", "#d5dce3", "#005387"))
SEVERITY = {"low": "#51606f", "medium": "#b58900", "high": "#c2570c", "critical": "#b3261e"}
STATUS = {"needs_review": "Needs review", "needs_inspection": "Needs inspection", "confirmed": "Confirmed", "assigned": "Assigned",
          "resolved": "Resolved, to verify", "closed": "Closed", "false_positive": "False positive"}
NOTE = ("AI findings are indications that a person should check; they can miss violations and can be wrong. This report lists recorded "
        "observations. It is not a certificate of compliance and does not replace a statutory inspection.")

H1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=INK)
H2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=11.5, leading=15, textColor=INK, spaceBefore=14, spaceAfter=5)
P = ParagraphStyle("p", fontName="Helvetica", fontSize=8.8, leading=12, textColor=INK)
S = ParagraphStyle("s", parent=P, fontSize=7.8, leading=10.5, textColor=MUTED)


def _t(text, style=P):
    # Built-in PDF fonts only cover Latin-1.
    return Paragraph(escape(str(text if text is not None else "-")).encode("latin-1", "replace").decode("latin-1").replace("\n", "<br/>"), style)


def _table(header, rows, widths):
    t = Table([[_t(h, S) for h in header]] + [[c if hasattr(c, "wrap") else _t(c) for c in r] for r in rows], colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, 0), 0.8, INK), ("LINEBELOW", (0, 1), (-1, -1), 0.4, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("LEFTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return t


def _bars(rows, width=174 * mm):
    """Horizontal bars with the value printed next to each."""
    top = max([v for _, v, _ in rows] or [1]) or 1
    d = Drawing(width, 15 * len(rows) + 2)
    for i, (label, value, color) in enumerate(rows):
        y = 15 * (len(rows) - 1 - i)
        d.add(String(0, y + 4, label.encode("latin-1", "replace").decode("latin-1"), fontName="Helvetica", fontSize=8.5, fillColor=INK))
        d.add(Rect(58 * mm, y + 2, max(0.5, value / top * 100 * mm), 8.5, fillColor=colors.HexColor(color), strokeWidth=0))
        d.add(String(60 * mm + value / top * 100 * mm, y + 4, str(value), fontName="Helvetica-Bold", fontSize=8.5, fillColor=INK))
    return d


def _document(title, story):
    buf = io.BytesIO()

    def footer(canvas, doc):
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawString(18 * mm, 11 * mm, f"SafeSite 360  |  generated {local(utcnow()):%d %b %Y %H:%M} ({zone_name()})")
        canvas.drawRightString(192 * mm, 11 * mm, f"Page {doc.page}")

    SimpleDocTemplate(buf, pagesize=A4, title=title, author="SafeSite 360", leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                      bottomMargin=18 * mm).build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()


def safety_report(title, st, violations, author) -> bytes:
    story = [_t("Safety report", S), _t(title, H1), _t(f"{st['from']:%d %b %Y} to {st['to']:%d %b %Y}. Prepared for {author}.", S), Spacer(1, 10)]
    c, i, r = st["corrective"], st["inspections"], st["ai_review"]
    figures = [("Violations recorded", st["total"]), ("Still open", st["open"]), ("Overdue", st["overdue"]), ("Resolved", st["resolved"])]
    t = Table([[_t(v, ParagraphStyle("n", parent=H1, fontSize=20)) for _, v in figures], [_t(k, S) for k, _ in figures]], colWidths=[43.5 * mm] * 4)
    t.setStyle(TableStyle([("LINEABOVE", (0, 0), (-1, 0), 1.2, ACCENT), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    story += [t]
    if not st["total"]:
        story += [Spacer(1, 10), _t("No violations were recorded in this period. That can also mean that little was monitored or reported.")]
    else:
        story += [KeepTogether([_t("By severity", H2), _bars([(s.capitalize(), st["by_severity"][s], SEVERITY[s]) for s in reversed(SEVERITIES)])]),
                  KeepTogether([_t("By type", H2), _bars([(x["name"], x["total"], "#005387") for x in st["by_category"][:12]])])]
    story += [_t("Corrective action and inspections", H2), _table(["Measure", "Value"], [
        ["Median time to resolve", f"{c['median_hours_to_resolve']} hours" if c["median_hours_to_resolve"] is not None else "No resolved violations"],
        ["Resolved by the due date", f"{c['on_time']} of {c['with_due_date']}" if c["with_due_date"] else "No due dates set"],
        ["Inspections completed", f"{i['completed']} of {i['scheduled']} scheduled"],
        ["Inspection items passed / failed", f"{i['items_passed']} / {i['items_failed']}"],
        ["AI findings confirmed by a reviewer", f"{r['confirmed']} of {r['reviewed']} reviewed" if r["reviewed"] else "None reviewed"],
        ["Rejected as false positive", st["false_positives"]]], [80 * mm, 94 * mm])]
    for head, key in (("By project", "by_project"), ("By camera", "by_camera"), ("By responsible person", "by_assignee"), ("By contractor", "by_contractor")):
        if st[key] and not (key == "by_project" and len(st[key]) == 1):
            story += [_t(head, H2), _table(["Name", "Total", "Open", "Resolved", "Overdue"], [[x["name"], x["total"], x["open"], x["resolved"], x["overdue"]]
                                           for x in st[key][:25]], [82 * mm] + [23 * mm] * 4)]
    if violations:
        story += [_t("Violations" + (" (latest 200)" if len(violations) == 200 else ""), H2), _table(
            ["No.", "Date", "Violation", "Severity", "Status", "Where"],
            [[v.id, f"{local(v.created_at):%d %b %Y}", CATALOG[v.category]["label"] + (f": {v.description[:160]}" if v.description else ""),
              v.severity.capitalize(), STATUS[v.status], v.work_zone] for v in violations],
            [13 * mm, 22 * mm, 62 * mm, 19 * mm, 28 * mm, 30 * mm])]
    return _document(f"Safety report: {title}", story + [Spacer(1, 12), _t(NOTE, S)])


def media_report(job, project_name, violations) -> bytes:
    r = job.result or {}
    story = [_t("Photo analysis" if job.kind == "image" else "Video analysis", S), _t(job.filename, H1),
             _t(f"{project_name}. Uploaded {local(job.created_at):%d %b %Y %H:%M}.", S), Spacer(1, 8)]
    facts = f"People detected: {r.get('people', 0)}. Possible violations: {len(violations)}."
    if job.kind == "video":
        facts += f" Length {r.get('duration_s', 0)} s, {r.get('frames_analysed', 0)} frames analysed; a finding needs {r.get('confirm_frames')} agreeing frames."
    if r.get("too_dark"):
        facts += " The footage is too dark for a reliable result."
    story.append(_t(facts))
    for v in violations:
        block = [_t(f"#{v.id} {CATALOG[v.category]['label']}", H2),
                 _t(f"Severity {v.severity}. Status: {STATUS[v.status].lower()}. AI confidence {round((v.confidence or 0) * 100)}%."
                    + (f" First seen at {int(v.video_offset_s // 60)}:{int(v.video_offset_s % 60):02d}." if v.video_offset_s is not None else ""))]
        if v.evidence_key and len(violations) <= 40:
            block += [Spacer(1, 4), _evidence(v)]
        story.append(KeepTogether(block))
    return _document(f"Analysis of {job.filename}", story + [Spacer(1, 12), _t(NOTE, S)])


def _evidence(v):
    from PIL import Image, ImageDraw
    try:
        im = Image.open(io.BytesIO(storage.read(v.evidence_key))).convert("RGB")
    except Exception:  # noqa: BLE001
        return _t("Evidence image not available.", S)
    im.thumbnail((900, 900))
    draw = ImageDraw.Draw(im)
    for b in v.boxes or []:
        x, y, w, h = b["bbox"]
        draw.rectangle([x * im.width, y * im.height, (x + w) * im.width, (y + h) * im.height], outline=SEVERITY[v.severity], width=4)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=80)
    buf.seek(0)
    scale = min(120 * mm / im.width, 80 * mm / im.height)
    return PdfImage(buf, im.width * scale, im.height * scale, hAlign="LEFT")
