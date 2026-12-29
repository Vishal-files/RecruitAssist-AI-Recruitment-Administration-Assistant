"""Human-approved interview packet PDF/JSON. No evaluation or contact details."""
from io import BytesIO
import json
import re
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, KeepTogether


def packet(workflow, run_id):
    state = workflow.approved(run_id)
    # Deliberately separate candidate extraction from role-only interview packet.
    return {"workflow_id": state["id"], "role": state["job"]["title"], "role_topics": state["job"]["skills"],
            "questions": state["questions"], "review": state["review"], "mode": state["mode_used"],
            "notice": "Administrative interview draft approved for export; no candidate assessment or hiring decision."}


def json_report(workflow, run_id):
    state = workflow.approved(run_id)
    result = packet(workflow, run_id)
    # Exclude contact fields by default; extracted evidence is not an assessment.
    result["candidate_record"] = {k:v for k,v in state["candidate"].items() if k not in ("email", "phone")}
    result["record_notice"] = "Unverified source excerpts; verify manually. Contact details omitted."
    return json.dumps(result, indent=2, ensure_ascii=False).encode("utf-8")


def pdf_report(workflow, run_id):
    data = packet(workflow, run_id)
    buf = BytesIO()
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle("Brand", fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=colors.HexColor("#087f8c"), spaceAfter=12))
    styles.add(ParagraphStyle("Topic", fontName="Helvetica-Bold", fontSize=10, leading=12, textColor=colors.HexColor("#087f8c"), spaceAfter=4))
    styles.add(ParagraphStyle("Question", fontName="Helvetica-Bold", fontSize=10.5, leading=13.5, textColor=colors.HexColor("#12243a"), spaceAfter=3))
    styles.add(ParagraphStyle("Meta", fontName="Helvetica", fontSize=9, leading=13, textColor=colors.HexColor("#536581"), spaceAfter=4))
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=46, leftMargin=46, topMargin=46, bottomMargin=48, title="RecruitAssist | Interview packet", author="RecruitAssist AI")
    P = lambda value, style="BodyText": Paragraph(escape(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(value))), styles[style])
    story = [P("RECRUITASSIST AI   /   APPROVED PACKET", "Brand"),
             P("Interview preparation", "Title"), P(data["role"], "Heading2"),
             P("Role topics: " + (", ".join(data["role_topics"]) or "General role questions"), "Meta"),
             P("Reviewed by: " + data["review"]["reviewer"] + " | " + data["review"]["at"], "Meta"),
             P("Workflow: " + data["workflow_id"], "Meta"), Spacer(1, 12)]
    for i, q in enumerate(data["questions"], 1):
        story.append(KeepTogether([P(f"{i:02d}  /  {q['topic']}", "Topic"), P(q["question"], "Question"), P("Follow-up: " + q["follow_up"], "Meta"), Spacer(1, 7)]))
    story += [Spacer(1, 8), P(data["notice"], "Meta")]
    def footer(canvas, d):
        canvas.setStrokeColor(colors.HexColor("#dbe4ea")); canvas.line(46, 36, A4[0]-46, 36)
        canvas.setFillColor(colors.HexColor("#536581")); canvas.setFont("Helvetica", 8)
        canvas.drawString(46, 24, "RecruitAssist AI | Role-based questions")
        canvas.drawRightString(A4[0]-46, 24, str(d.page))
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()
