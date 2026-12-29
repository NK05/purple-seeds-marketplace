from io import BytesIO
from datetime import timedelta
from html import escape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Spacer, Paragraph
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4


def document(record):
    data = record.snapshot
    stream = BytesIO()
    doc = SimpleDocTemplate(stream, pagesize=A4, leftMargin=42, rightMargin=42,
                            topMargin=130, bottomMargin=70, title=record.number)
    ink = HexColor('#29144c')
    styles = getSampleStyleSheet()

    def banner(c, doc):
        c.setFillColor(ink)
        c.rect(0, 735, 596, 108, fill=1, stroke=0)
        c.setFont('Helvetica-Bold', 11)
        c.setFillColor(HexColor('#daff9c'))
        c.saveState()
        c.translate(48, 816)
        c.scale(.7, -.7)
        mark = c.beginPath()
        mark.moveTo(17, 32)
        mark.curveTo(4, 31, 0, 21, 2, 10)
        mark.curveTo(14, 11, 19, 18, 17, 32)
        mark.moveTo(19, 32)
        mark.curveTo(18, 19, 23, 12, 33, 13)
        mark.curveTo(34, 25, 29, 31, 19, 32)
        mark.moveTo(17, 15)
        mark.curveTo(10, 10, 10, 5, 17, 0)
        mark.curveTo(24, 5, 24, 10, 17, 15)
        c.drawPath(mark, stroke=0, fill=1)
        c.restoreState()
        c.drawString(84, 802, 'PURPLE SEEDS   /   DEMO')
        if record.previous:
            c.drawRightString(547, 810, 'Revises ' + record.previous)
        c.setFillColor(white)
        c.setFont('Helvetica-Bold', 26)
        c.drawString(48, 772, record.company)
        c.setFont('Helvetica', 10)
        c.drawString(48, 750, 'Estimate valid through ' + (record.created + timedelta(days=14)).strftime('%d %b %Y'))
        c.setFont('Helvetica', 12)
        c.drawRightString(547, 790, record.number)
        c.drawRightString(547, 768, record.created.strftime('%d %b %Y'))
        c.setFillColor(ink)
        c.setFont('Helvetica', 10)
        c.drawString(48, 34, 'Sample prices in USD. Taxes excluded. No order or payment has been made.')
        c.drawRightString(547, 34, str(doc.page))

    rows = [['PACKAGE AND EXTRAS', 'QTY', 'UNIT', 'LINE COST']]
    for line in data['lines']:
        for index, cost in enumerate(line['charges']):
            title = '<b>' + escape(line['title']) + '</b><br/>' if index == 0 else ''
            rows.append([Paragraph(title + escape(cost['name'] + ' / per ' + cost['unit']), styles['BodyText']),
                         cost['qty'], '$' + str(cost['price']), f"${cost['amount']:,} {cost['period']}"])
    common = [('ALIGN', (1, 0), (-1, -1), 'RIGHT'), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
              ('TOPPADDING', (0, 0), (-1, -1), 12), ('BOTTOMPADDING', (0, 0), (-1, -1), 12)]
    items = Table(rows, [260, 42, 65, 132], repeatRows=1, style=TableStyle(common + [
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('LINEBELOW', (0, 0), (-1, -1), .5, HexColor('#d8cfed'))]))
    summary = [[title, f"${data[key]:,}"] for title, key in [
        ('One-time items', 'once'), ('Installation', 'install'),
        ('Monthly subscriptions', 'monthly'), ('First month including setup', 'total')]]
    total = Table(summary, [350, 149], splitByRow=0, style=TableStyle(common + [
        ('BACKGROUND', (0, 0), (-1, -1), HexColor('#f3edff')),
        ('BACKGROUND', (0, -1), (-1, -1), ink), ('TEXTCOLOR', (0, -1), (-1, -1), white),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold')]))
    doc.build([items, Spacer(1, 24), total, Spacer(1, 18),
               Paragraph('Installation covers initial configuration at one site when selected. Charges marked monthly recur after the first month. Confirm the scope and start date with your supplier using the reference above.', styles['BodyText'])],
              onFirstPage=banner, onLaterPages=banner)
    return stream.getvalue()
