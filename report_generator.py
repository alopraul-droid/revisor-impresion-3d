"""
report_generator.py

Genera un PDF de reporte para cada revisión de archivo, con los datos del
alumno, el resultado del análisis y los hallazgos encontrados. Se genera
en memoria (BytesIO) para ofrecerlo como descarga directa desde Streamlit,
sin necesidad de guardar nada en disco ni en una base de datos.
"""

from datetime import datetime
from io import BytesIO

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable,
)

SEVERITY_COLORS = {
    "Crítico": colors.HexColor("#C0392B"),
    "Advertencia": colors.HexColor("#B7950B"),
    "Informativo": colors.HexColor("#2874A6"),
}


def _severity_style(styles, severidad):
    return ParagraphStyle(
        f"sev_{severidad}",
        parent=styles["Normal"],
        textColor=SEVERITY_COLORS.get(severidad, colors.black),
        spaceAfter=4,
    )


def generate_report_pdf(
    nombre: str,
    proposito: str,
    tipo_impresion: str,
    impresora: str,
    material: str,
    nombre_archivo: str,
    findings: list,
    parametros_detectados: dict | None = None,
) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=letter,
        topMargin=2 * cm, bottomMargin=2 * cm, leftMargin=2 * cm, rightMargin=2 * cm,
    )
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("Laboratorio de Prototipado", styles["Title"]))
    story.append(Paragraph("Reporte de revisión de impresión 3D", styles["Heading2"]))
    story.append(Spacer(1, 6))
    story.append(HRFlowable(width="100%", color=colors.grey))
    story.append(Spacer(1, 12))

    criticos = [f for f in findings if f.severidad == "Crítico"]
    advertencias = [f for f in findings if f.severidad == "Advertencia"]

    if criticos:
        resultado, color = "RECHAZADO — Corregir errores críticos antes de imprimir", SEVERITY_COLORS["Crítico"]
    elif advertencias:
        resultado, color = "APROBADO CON ADVERTENCIAS — Revisar antes de imprimir", SEVERITY_COLORS["Advertencia"]
    else:
        resultado, color = "APROBADO — Sin problemas evidentes", colors.HexColor("#1E8449")

    resultado_style = ParagraphStyle("resultado", parent=styles["Heading2"], textColor=color)
    story.append(Paragraph(resultado, resultado_style))
    story.append(Spacer(1, 12))

    datos = [
        ["Alumno:", nombre],
        ["Propósito de la impresión:", proposito],
        ["Tipo de impresión:", tipo_impresion],
        ["Impresora:", impresora or "—"],
        ["Material / Resina:", material or "—"],
        ["Archivo analizado:", nombre_archivo],
        ["Fecha y hora:", datetime.now().strftime("%d/%m/%Y %H:%M")],
    ]
    tabla_datos = Table(datos, colWidths=[5.5 * cm, 10 * cm])
    tabla_datos.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(tabla_datos)
    story.append(Spacer(1, 14))

    if parametros_detectados:
        story.append(Paragraph("Parámetros detectados en el archivo", styles["Heading3"]))
        filas = [[k, str(v) if v is not None else "—"] for k, v in parametros_detectados.items()]
        tabla_param = Table(filas, colWidths=[7 * cm, 8 * cm])
        tabla_param.setStyle(TableStyle([
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D9D9D9")),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F2F2F2")),
        ]))
        story.append(tabla_param)
        story.append(Spacer(1, 14))

    story.append(Paragraph("Hallazgos", styles["Heading3"]))
    if not findings:
        story.append(Paragraph("No se registraron hallazgos.", styles["Normal"]))
    else:
        for sev_group, titulo in [("Crítico", "Errores críticos"), ("Advertencia", "Advertencias"), ("Informativo", "Información")]:
            items = [f for f in findings if f.severidad == sev_group]
            if not items:
                continue
            story.append(Paragraph(titulo, styles["Heading4"]))
            style = _severity_style(styles, sev_group)
            for f in items:
                story.append(Paragraph(f"- {f.mensaje}", style))
            story.append(Spacer(1, 6))

    story.append(Spacer(1, 20))
    story.append(HRFlowable(width="100%", color=colors.grey))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "Este reporte es una ayuda de validación automática y no sustituye la supervisión "
        "del encargado del laboratorio. Genera un reporte nuevo si modificas el archivo o "
        "los parámetros de impresión.",
        styles["Italic"],
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer.read()
