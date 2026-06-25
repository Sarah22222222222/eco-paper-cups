from db import get_connection
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
import io
from datetime import datetime
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import os

BLUE = colors.HexColor('#2d6a8f')
BLUE_LIGHT = colors.HexColor('#89CFF0')
BLUE_MID = colors.HexColor('#5BA3C9')
INK = colors.HexColor('#0f1923')
MUTED = colors.HexColor('#8fa5b8')
PAPER = colors.HexColor('#f7f9fb')
DANGER = colors.HexColor('#c0392b')
SUCCESS = colors.HexColor('#1a7a4a')

font_path = os.path.join(os.path.dirname(__file__), '..', 'static', 'DejaVuSans.ttf')
font_path_bold = os.path.join(os.path.dirname(__file__), '..', 'static', 'DejaVuSans-Bold.ttf')
pdfmetrics.registerFont(TTFont('DejaVu', font_path))
pdfmetrics.registerFont(TTFont('DejaVuBold', font_path_bold))

def get_date_raport(luna, an):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT p.denumire, SUM(rp.cantitate_realizata) AS total
        FROM raport_productie rp
        JOIN produs p ON p.id = rp.id_produs
        WHERE MONTH(rp.data) = %s AND YEAR(rp.data) = %s
        GROUP BY p.id, p.denumire
        ORDER BY total DESC
    """, (luna, an))
    productie = cursor.fetchall()

    cursor.execute("""
        SELECT COALESCE(SUM(cantitate_realizata), 0) AS total
        FROM raport_productie
        WHERE MONTH(data) = %s AND YEAR(data) = %s
    """, (luna, an))
    total_productie = cursor.fetchone()["total"]

    cursor.execute("""
        SELECT c.id, cl.denumire_firma, c.data, c.status_comanda,
               COALESCE(SUM(dc.cantitate * dc.pret_vanzare * (1 - dc.discount/100)), 0) AS valoare
        FROM comanda c
        JOIN client cl ON cl.id = c.id_client
        LEFT JOIN detaliu_comanda dc ON dc.id_comanda = c.id
        WHERE MONTH(c.data) = %s AND YEAR(c.data) = %s
        GROUP BY c.id, cl.denumire_firma, c.data, c.status_comanda
        ORDER BY c.data DESC
    """, (luna, an))
    comenzi = cursor.fetchall()

    cursor.execute("""
        SELECT COUNT(*) AS total_comenzi,
               COALESCE(SUM(dc.cantitate * dc.pret_vanzare * (1 - dc.discount/100)), 0) AS valoare_totala
        FROM comanda c
        LEFT JOIN detaliu_comanda dc ON dc.id_comanda = c.id
        WHERE MONTH(c.data) = %s AND YEAR(c.data) = %s
    """, (luna, an))
    sumar_vanzari = cursor.fetchone()

    cursor.execute("""
        SELECT denumire, unitate_masura, stoc_actual, stoc_critic,
               CASE WHEN stoc_actual < stoc_critic THEN 'critic' ELSE 'ok' END AS status
        FROM materie_prima
        ORDER BY status DESC, denumire ASC
    """)
    materii = cursor.fetchall()

    cursor.execute("""
        SELECT denumire, stoc_actual, stoc_critic,
               CASE WHEN stoc_actual < stoc_critic THEN 'critic' ELSE 'ok' END AS status
        FROM produs
        ORDER BY status DESC, denumire ASC
    """)
    produse_stoc = cursor.fetchall()

    conn.close()

    return {
        "productie": productie,
        "total_productie": int(total_productie),
        "comenzi": comenzi,
        "total_comenzi": int(sumar_vanzari["total_comenzi"]),
        "valoare_totala": float(sumar_vanzari["valoare_totala"]),
        "materii": materii,
        "produse_stoc": produse_stoc
    }

def genereaza_pdf(luna, an):
    date = get_date_raport(luna, an)
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )

    luni_ro = {
        1: 'Ianuarie', 2: 'Februarie', 3: 'Martie',
        4: 'Aprilie', 5: 'Mai', 6: 'Iunie',
        7: 'Iulie', 8: 'August', 9: 'Septembrie',
        10: 'Octombrie', 11: 'Noiembrie', 12: 'Decembrie'
    }
    nume_luna = luni_ro.get(int(luna), str(luna))

    stil_titlu = ParagraphStyle('titlu', fontName='DejaVuBold', fontSize=22, textColor=INK, spaceAfter=4)
    stil_subtitlu = ParagraphStyle('subtitlu', fontName='DejaVu', fontSize=10, textColor=MUTED, spaceAfter=2)
    stil_sectiune = ParagraphStyle('sectiune', fontName='DejaVuBold', fontSize=11, textColor=BLUE, spaceBefore=16, spaceAfter=8)
    stil_normal = ParagraphStyle('normal', fontName='DejaVu', fontSize=9, textColor=INK, spaceAfter=4)

    elemente = []

    
    elemente.append(Paragraph(f"Raport Lunar — {nume_luna} {an}", stil_titlu))
    elemente.append(Spacer(1, 0.2*cm))  
    elemente.append(Paragraph(f"Eco Paper Cups  ·  Generat la {datetime.now().strftime('%d.%m.%Y %H:%M')}", stil_subtitlu))
    elemente.append(Spacer(1, 0.3*cm))
    elemente.append(HRFlowable(width="100%", thickness=2, color=BLUE_MID))
    elemente.append(Spacer(1, 0.4*cm))

    
    elemente.append(Paragraph("Sumar Executiv", stil_sectiune))
    date_sumar = [
        ['Indicator', 'Valoare'],
        ['Total bucăți produse', f"{date['total_productie']:,} buc"],
        ['Total comenzi primite', f"{date['total_comenzi']} comenzi"],
        ['Valoare totală vânzări', f"{date['valoare_totala']:.2f} lei"],
        ['Materii prime sub stoc critic', f"{sum(1 for m in date['materii'] if m['status'] == 'critic')} materii"],
        ['Produse finite sub stoc critic', f"{sum(1 for p in date['produse_stoc'] if p['status'] == 'critic')} produse"],
    ]
    tabel_sumar = Table(date_sumar, colWidths=[10*cm, 6*cm])
    tabel_sumar.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), BLUE),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'DejaVuBold'),
        ('FONTSIZE', (0,0), (-1,0), 9),
        ('FONTNAME', (0,1), (-1,-1), 'DejaVu'),
        ('FONTSIZE', (0,1), (-1,-1), 9),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, PAPER]),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e0e8f0')),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('LEFTPADDING', (0,0), (-1,-1), 12),
    ]))
    elemente.append(tabel_sumar)
    elemente.append(Spacer(1, 0.5*cm))

    
    elemente.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor('#e0e8f0')))
    elemente.append(Paragraph("1. Raport Producție", stil_sectiune))
    if date['productie']:
        date_prod = [['Produs', 'Cantitate Realizată']]
        for p in date['productie']:
            date_prod.append([p['denumire'], f"{int(p['total']):,} buc"])
        date_prod.append(['TOTAL', f"{date['total_productie']:,} buc"])
        tabel_prod = Table(date_prod, colWidths=[12*cm, 4*cm])
        tabel_prod.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), BLUE_MID),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('FONTNAME', (0,0), (-1,0), 'DejaVuBold'),
            ('FONTSIZE', (0,0), (-1,-1), 9),
            ('FONTNAME', (0,-1), (-1,-1), 'DejaVuBold'),
            ('BACKGROUND', (0,-1), (-1,-1), PAPER),
            ('ROWBACKGROUNDS', (0,1), (-1,-2), [colors.white, PAPER]),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e0e8f0')),
            ('TOPPADDING', (0,0), (-1,-1), 8),
            ('BOTTOMPADDING', (0,0), (-1,-1), 8),
            ('LEFTPADDING', (0,0), (-1,-1), 12),
            ('ALIGN', (1,0), (1,-1), 'RIGHT'),
        ]))
        elemente.append(tabel_prod)
    else:
        elemente.append(Paragraph("Nu există înregistrări de producție pentru această lună.", stil_normal))
    elemente.append(Spacer(1, 0.5*cm))

    
    elemente.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor('#e0e8f0')))
    elemente.append(Paragraph("2. Raport Vânzări", stil_sectiune))
    if date['comenzi']:
        date_ven = [['#', 'Client', 'Data', 'Status', 'Valoare']]
        for c in date['comenzi']:
            date_ven.append([
                str(c['id']),
                str(c['denumire_firma'])[:25],
                str(c['data']),
                c['status_comanda'],
                f"{float(c['valoare']):.2f} lei"
            ])
        tabel_ven = Table(date_ven, colWidths=[1.2*cm, 6*cm, 2.5*cm, 3*cm, 3.3*cm])
        tabel_ven.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), BLUE_MID),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('FONTNAME', (0,0), (-1,0), 'DejaVuBold'),
            ('FONTSIZE', (0,0), (-1,-1), 8),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, PAPER]),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e0e8f0')),
            ('TOPPADDING', (0,0), (-1,-1), 7),
            ('BOTTOMPADDING', (0,0), (-1,-1), 7),
            ('LEFTPADDING', (0,0), (-1,-1), 8),
            ('ALIGN', (4,0), (4,-1), 'RIGHT'),
        ]))
        elemente.append(tabel_ven)
        elemente.append(Spacer(1, 0.2*cm))
        elemente.append(Paragraph(
            f"<b>Total vânzări luna {nume_luna}: {date['valoare_totala']:.2f} lei</b>",
            ParagraphStyle('total', fontName='DejaVuBold', fontSize=10, textColor=BLUE, alignment=TA_RIGHT)
        ))
    else:
        elemente.append(Paragraph("Nu există comenzi pentru această lună.", stil_normal))
    elemente.append(Spacer(1, 0.5*cm))

    elemente.append(Spacer(1, 0.8*cm))
    elemente.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor('#e0e8f0')))
    elemente.append(Spacer(1, 0.2*cm))
    elemente.append(Paragraph(
        f"Document generat automat de Sistemul de Gestiune Eco Paper Cups  ·  {datetime.now().strftime('%d.%m.%Y')}",
        ParagraphStyle('footer', fontName='DejaVu', fontSize=7, textColor=MUTED, alignment=TA_CENTER)
    ))

    doc.build(elemente)
    buffer.seek(0)
    return buffer
    