from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_invoice_pdf(invoice):
    """Render a styled PDF invoice buffer using ReportLab."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title=f"Invoice {invoice.invoice_number}",
    )

    styles = getSampleStyleSheet()
    brand_teal = colors.HexColor('#0ea5e9')
    dark_slate = colors.HexColor('#0f172a')
    muted_slate = colors.HexColor('#475569')
    soft_bg = colors.HexColor('#f1f5f9')

    title_style = ParagraphStyle(
        'InvoiceTitle',
        parent=styles['Heading1'],
        fontSize=22,
        textColor=dark_slate,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        'InvoiceSubtitle',
        parent=styles['Normal'],
        fontSize=10,
        textColor=muted_slate,
    )
    section_label = ParagraphStyle(
        'SectionLabel',
        parent=styles['Normal'],
        fontSize=9,
        textColor=brand_teal,
        fontName='Helvetica-Bold',
        spaceAfter=3,
    )
    body_style = ParagraphStyle(
        'InvoiceBody',
        parent=styles['Normal'],
        fontSize=10,
        textColor=dark_slate,
        leading=14,
    )

    elements = []

    header_table = Table(
        [
            [
                Paragraph('<b>ClientSync Portal</b><br/><font size="9" color="#64748b">Project Delivery &amp; Billing</font>', title_style),
                Paragraph(
                    f'<b>INVOICE</b><br/>'
                    f'<font size="11" color="#0ea5e9">{invoice.invoice_number}</font><br/>'
                    f'<font size="9" color="#475569">Status: {invoice.get_status_display()}</font>',
                    ParagraphStyle('RightHeader', parent=body_style, alignment=2),
                ),
            ]
        ],
        colWidths=[3.8 * inch, 3.4 * inch],
    )
    header_table.setStyle(
        TableStyle(
            [
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 14),
                ('LINEBELOW', (0, 0), (-1, 0), 1.5, brand_teal),
            ]
        )
    )
    elements.append(header_table)
    elements.append(Spacer(1, 16))

    client_name = invoice.client.get_full_name() or invoice.client.username
    client_profile = getattr(invoice.client, 'profile', None)
    company_line = f"<br/>{client_profile.company}" if client_profile and client_profile.company else ""
    email_line = f"<br/>{invoice.client.email}" if invoice.client.email else ""

    meta_table = Table(
        [
            [
                Paragraph('BILL TO', section_label),
                Paragraph('PROJECT &amp; DATES', section_label),
            ],
            [
                Paragraph(f'<b>{client_name}</b>{company_line}{email_line}', body_style),
                Paragraph(
                    f'<b>Project:</b> {invoice.project.code} - {invoice.project.name}<br/>'
                    f'<b>Issue Date:</b> {invoice.issue_date.strftime("%b %d, %Y")}<br/>'
                    f'<b>Due Date:</b> {invoice.due_date.strftime("%b %d, %Y")}',
                    body_style,
                ),
            ],
        ],
        colWidths=[3.6 * inch, 3.6 * inch],
    )
    meta_table.setStyle(
        TableStyle(
            [
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('BACKGROUND', (0, 0), (-1, -1), soft_bg),
                ('LEFTPADDING', (0, 0), (-1, -1), 12),
                ('RIGHTPADDING', (0, 0), (-1, -1), 12),
                ('TOPPADDING', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 1), (-1, 1), 10),
            ]
        )
    )
    elements.append(meta_table)
    elements.append(Spacer(1, 20))

    item_rows = [['Description', 'Qty', 'Unit Price', 'Line Total']]
    items = list(invoice.items.all())
    if items:
        for item in items:
            item_rows.append(
                [
                    Paragraph(item.description, body_style),
                    f"{item.quantity}",
                    f"${item.unit_price:,.2f}",
                    f"${item.line_total:,.2f}",
                ]
            )
    else:
        item_rows.append(['No line items added', '0', '$0.00', '$0.00'])

    items_table = Table(item_rows, colWidths=[3.8 * inch, 0.9 * inch, 1.2 * inch, 1.3 * inch])
    items_table.setStyle(
        TableStyle(
            [
                ('BACKGROUND', (0, 0), (-1, 0), dark_slate),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
                ('ALIGN', (0, 0), (0, -1), 'LEFT'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ('LEFTPADDING', (0, 0), (-1, -1), 10),
                ('RIGHTPADDING', (0, 0), (-1, -1), 10),
            ]
        )
    )
    elements.append(items_table)
    elements.append(Spacer(1, 14))

    totals_table = Table(
        [
            ['', 'Subtotal:', f"${invoice.subtotal:,.2f}"],
            ['', f'Tax ({invoice.tax_rate}%):', f"${invoice.tax_amount:,.2f}"],
            ['', 'Total Due:', f"${invoice.total_amount:,.2f}"],
        ],
        colWidths=[4.2 * inch, 1.6 * inch, 1.4 * inch],
    )
    totals_table.setStyle(
        TableStyle(
            [
                ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
                ('FONTNAME', (1, 2), (-1, 2), 'Helvetica-Bold'),
                ('FONTSIZE', (1, 2), (-1, 2), 12),
                ('TEXTCOLOR', (1, 2), (-1, 2), brand_teal),
                ('LINEABOVE', (1, 2), (-1, 2), 1, dark_slate),
                ('TOPPADDING', (0, 0), (-1, -1), 5),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(totals_table)

    if invoice.notes:
        elements.append(Spacer(1, 20))
        elements.append(Paragraph('NOTES &amp; PAYMENT TERMS', section_label))
        elements.append(Paragraph(invoice.notes.replace('\n', '<br/>'), subtitle_style))

    doc.build(elements)
    buffer.seek(0)
    return buffer
