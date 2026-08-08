"""
sla_parser.py

Los slicers de resina (Chitubox, Lychee, Anycubic Workshop) generan
archivos binarios propietarios, no G-code de texto plano. Esta primera
versión:

1. Detecta el formato por extensión.
2. Para Chitubox (.ctb/.cbddlp), valida la firma binaria del archivo
   (estructura documentada por la comunidad).
3. Para Lychee y Anycubic, deja preparado el punto de extensión: se
   necesita un archivo real de muestra para mapear los offsets exactos
   de exposición, lift, capas base, etc.

Esto es intencionalmente conservador: es mejor avisar que un dato no
se pudo leer, que inventar un valor.
"""

import struct
from dataclasses import dataclass, field

CTB_MAGIC_NUMBERS = {0x12FD0086, 0x12FD0106, 0x12FD0107}


@dataclass
class SLAFileData:
    format_detected: str = "Desconocido"
    exposure_time_s: float = None
    bottom_exposure_time_s: float = None
    bottom_layers: int = None
    layer_height_mm: float = None
    lift_height_mm: float = None
    lift_speed: float = None
    off_time_s: float = None
    parse_warnings: list = field(default_factory=list)


def detect_sla_format(filename: str) -> str:
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    mapping = {
        "ctb": "Chitubox (.ctb)",
        "cbddlp": "Chitubox (.cbddlp)",
        "lys": "Lychee (.lys)",
        "pwmx": "Anycubic Workshop (.pwmx)",
        "pwma": "Anycubic Workshop (.pwma)",
        "pw0": "Anycubic Workshop (.pw0)",
    }
    return mapping.get(ext, f"Desconocido (extensión .{ext})")


def parse_sla_file(file_bytes: bytes, filename: str) -> SLAFileData:
    data = SLAFileData()
    data.format_detected = detect_sla_format(filename)

    if data.format_detected.startswith("Chitubox"):
        try:
            magic = struct.unpack("<I", file_bytes[0:4])[0]
            if magic in CTB_MAGIC_NUMBERS:
                data.parse_warnings.append(
                    "Firma de archivo CTB reconocida. La extracción detallada de "
                    "exposición/lift/capas base aún no está calibrada — se necesita "
                    "un archivo real del laboratorio para mapear los offsets exactos "
                    "de esta versión del formato."
                )
            else:
                data.parse_warnings.append(
                    "No se reconoció la firma binaria esperada para un archivo CTB. "
                    "Verifica que el archivo no esté corrupto o sea de una versión distinta."
                )
        except Exception as e:
            data.parse_warnings.append(f"No se pudo leer el header del archivo: {e}")

    elif data.format_detected.startswith(("Lychee", "Anycubic")):
        data.parse_warnings.append(
            f"El parser para {data.format_detected} todavía no está implementado en "
            "detalle. Por ahora solo se valida que el archivo tenga la extensión correcta; "
            "se necesita un archivo de muestra real para mapear su estructura binaria."
        )
    else:
        data.parse_warnings.append(
            "Formato de archivo no reconocido como SLA soportado (Chitubox/Lychee/Anycubic)."
        )

    return data
