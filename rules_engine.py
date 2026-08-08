"""
rules_engine.py

Compara los datos extraídos de un archivo (por fdm_parser o sla_parser)
contra los parámetros de referencia de la base de conocimiento, y genera
una lista de "findings" (hallazgos) clasificados por severidad.

Cualquier verificación que no se pueda inferir del archivo (ej. "¿limpiaste
la cama?") se resuelve con las confirmaciones del alumno en el formulario,
no con el motor de reglas.
"""

from dataclasses import dataclass

CRITICO = "Crítico"
ADVERTENCIA = "Advertencia"
INFORMATIVO = "Informativo"


@dataclass
class Finding:
    severidad: str
    mensaje: str
    origen: str  # "parametro" | "checklist"


def _safe_float(value):
    try:
        if value is None:
            return None
        f = float(value)
        return None if f != f else f  # descarta NaN
    except (TypeError, ValueError):
        return None


def evaluate_fdm(gcode_data, kb, impresora, material) -> list[Finding]:
    findings: list[Finding] = []
    params = kb.get_material_params(impresora, material)

    if params is None:
        findings.append(Finding(
            ADVERTENCIA,
            f"No hay parámetros de referencia registrados para '{impresora}' + '{material}' "
            "en la base de conocimiento. No se pudo validar temperatura ni velocidad "
            "automáticamente; agrega esta combinación en el Panel Admin.",
            "parametro",
        ))
    else:
        lo = _safe_float(params.get("Temp. extrusor mín (°C)"))
        hi = _safe_float(params.get("Temp. extrusor máx (°C)"))
        if gcode_data.extruder_temp is not None and lo is not None and hi is not None:
            if not (lo <= gcode_data.extruder_temp <= hi):
                findings.append(Finding(
                    CRITICO,
                    f"Temperatura de extrusor detectada ({gcode_data.extruder_temp}°C) fuera "
                    f"del rango recomendado para {material} ({lo}-{hi}°C).",
                    "parametro",
                ))

        lo = _safe_float(params.get("Temp. cama mín (°C)"))
        hi = _safe_float(params.get("Temp. cama máx (°C)"))
        if gcode_data.bed_temp is not None and lo is not None and hi is not None:
            if not (lo <= gcode_data.bed_temp <= hi):
                findings.append(Finding(
                    CRITICO,
                    f"Temperatura de cama detectada ({gcode_data.bed_temp}°C) fuera del rango "
                    f"recomendado para {material} ({lo}-{hi}°C).",
                    "parametro",
                ))

        rec_layer = _safe_float(params.get("Altura de capa recomendada (mm)"))
        if gcode_data.layer_height is not None and rec_layer is not None:
            if abs(gcode_data.layer_height - rec_layer) > 0.05:
                findings.append(Finding(
                    INFORMATIVO,
                    f"Altura de capa ({gcode_data.layer_height}mm) distinta a la recomendada "
                    f"({rec_layer}mm) para {material}. No es necesariamente un error.",
                    "parametro",
                ))

        max_speed = _safe_float(params.get("Vel. primera capa máx (mm/s)"))
        if gcode_data.first_layer_speed_mm_s is not None and max_speed is not None:
            if gcode_data.first_layer_speed_mm_s > max_speed:
                findings.append(Finding(
                    ADVERTENCIA,
                    f"Velocidad de primera capa ({gcode_data.first_layer_speed_mm_s} mm/s) "
                    f"supera el máximo recomendado ({max_speed} mm/s) para {material}; "
                    "riesgo de mala adhesión.",
                    "parametro",
                ))

    if gcode_data.has_prime_line is False:
        findings.append(Finding(
            ADVERTENCIA,
            "No se detectó línea de purga (prime line) al inicio de la impresión.",
            "checklist",
        ))
    elif gcode_data.has_prime_line is None and gcode_data.uses_firmware_macro:
        findings.append(Finding(
            INFORMATIVO,
            "La purga/preparación inicial parece gestionarse por una macro del firmware "
            "(ej. Klipper 'START_PRINT') y no es verificable directamente desde el archivo.",
            "checklist",
        ))

    return findings


def evaluate_manual_checklist(manual_checklist_df, confirmaciones: dict) -> list[Finding]:
    """Genera hallazgos a partir de las casillas de confirmación del alumno,
    construidas dinámicamente desde kb.get_manual_checklist(tipo). Si el
    alumno no marcó un paso, se agrega un finding con la severidad definida
    en la propia base de conocimiento (columna 'Severidad si falta')."""
    findings: list[Finding] = []
    for _, row in manual_checklist_df.iterrows():
        paso = row["Paso / verificación"]
        severidad = row.get("Severidad si falta")
        if severidad not in (CRITICO, ADVERTENCIA, INFORMATIVO):
            severidad = ADVERTENCIA
        if not confirmaciones.get(paso, False):
            findings.append(Finding(severidad, f"No confirmaste: {paso}.", "checklist"))
    return findings
