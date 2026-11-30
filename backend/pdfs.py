"""PDF documents built with ReportLab."""
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

NAVY = colors.HexColor("#0b2447")
STYLES = getSampleStyleSheet()
INVOICE_NOTE = ("This document is NOT a KRA eTIMS tax invoice and has not been transmitted to KRA. "
                "Where an electronic tax invoice is required, issue it through KRA eTIMS.")


def p(value, style="BodyText"):
    """User text is escaped so it cannot be read as ReportLab markup."""
    return Paragraph(escape(str(value)).replace("\n", "<br/>"), STYLES[style])


def build(story):
    out = BytesIO()
    SimpleDocTemplate(out, pagesize=A4).build(story)
    out.seek(0)
    return out


def invoice(i, client, items):
    rows = [["Description", "Qty", "Unit price (KES)", "Amount (KES)"]]
    rows += [[p(x["description"]), f"{float(x['quantity']):g}", f"{float(x['unit_price']):,.2f}",
              f"{float(x['line_total']):,.2f}"] for x in items]
    rows.append(["", "", "Total", f"{float(i['total']):,.2f}"])
    rows.append(["", "", "Paid", f"{float(i['paid']):,.2f}"])
    rows.append(["", "", "Balance due", f"{float(i['balance']):,.2f}"])
    table = Table(rows, colWidths=[230, 40, 90, 90], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -4), 0.5, colors.lightgrey), ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("FONTNAME", (2, -1), (-1, -1), "Helvetica-Bold"), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    contact = f"{client['name']}\n{client['email']}\n{client['phone'] or ''}"
    return build([p(i["business_name"], "Title"), p(f"{i['doc_type'].upper()} {i['invoice_number']}", "Heading2"),
                  p(f"Date: {i['invoice_date']}\nPayment deadline: {i['due_date']}\nStatus: {i['status']}"),
                  Spacer(1, 10), p("Bill to", "Heading3"), p(contact), Spacer(1, 14), table,
                  Spacer(1, 20), p(INVOICE_NOTE, "Italic")])


def contract(organisation, e, row, details, fields):
    story = [p("EMPLOYMENT CONTRACT - DRAFT FOR REVIEW", "Title"),
             p(f"Employer: {organisation}\nEmployee: {e['full_name']}\nNationality: {e['nationality']}\n"
               f"Job title: {e['job_title']}\nEmployment type: {e['employment_type']}\n"
               f"Start date (and start of continuous employment): {e['start_date']}\n"
               f"End date: {row['end_date'] or 'Not fixed'}\n"
               f"Gross salary: KES {float(e['salary']):,.2f}")]
    for field, label, _ in fields:
        story += [p(label, "Heading3"), p(details.get(field) or "Not stated")]
    if e["is_foreign"]:
        story += [p("Work authorization", "Heading3"),
                  p("This draft does not show that the employee is authorized to work. "
                    "Employment depends on the appropriate permit or pass.")]
    story += [Spacer(1, 30), p("Employer signature: ______________________   Date: ____________"),
              Spacer(1, 18), p("Employee signature: ______________________   Date: ____________"),
              Spacer(1, 24), p("Template output for review by an authorized professional. "
                               "It is not legal advice or a statement of compliance.", "Italic")]
    return build(story)
