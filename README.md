# Revisor de Impresión 3D — Laboratorio de Prototipado

App para que los alumnos revisen su archivo de impresión (FDM o SLA) antes
de imprimir, validando parámetros contra la base de conocimiento del
laboratorio y detectando errores comunes u omisiones.

## Estructura del proyecto

```
gcode_reviewer_app/
├── app.py                     # App principal (formulario + análisis)
├── knowledge_base.py          # Carga y consulta la base de conocimiento (Excel)
├── fdm_parser.py               # Parser de archivos G-code (FDM)
├── sla_parser.py                # Parser inicial de archivos SLA (Chitubox/Lychee/Anycubic)
├── rules_engine.py             # Motor de reglas: compara datos extraídos vs. base de conocimiento
├── pages/
│   └── 1_Panel_Admin.py        # Panel para editar la base de conocimiento sin tocar código
├── data/
│   └── plantilla_base_conocimiento_gcode.xlsx   # Base de conocimiento (fuente de verdad)
├── sample_files/
│   └── pieza_prueba_pla.gcode  # Archivo de ejemplo para pruebas
└── requirements.txt
```

## Cómo correrla en local

```bash
cd gcode_reviewer_app
pip install -r requirements.txt
streamlit run app.py
```

Se abrirá en `http://localhost:8501`.

## Cómo desplegarla gratis (Streamlit Community Cloud)

1. Sube esta carpeta a un repositorio de GitHub (puede ser privado).
2. Entra a https://share.streamlit.io con tu cuenta de GitHub.
3. Selecciona el repositorio y como archivo principal indica `app.py`.
4. En "Advanced settings" → "Secrets", agrega:
   ```
   ADMIN_PASSWORD = "elige-una-contraseña-segura"
   ```
5. Deploy. En unos minutos tendrás una URL pública tipo
   `tuapp.streamlit.app`.

## Panel de administración

Disponible en la barra lateral como "Panel Admin". Pide la contraseña
configurada en `ADMIN_PASSWORD` y permite editar cualquiera de las hojas
de la base de conocimiento (impresoras, parámetros, checklist, errores,
tips) directamente desde el navegador, sin tocar código ni el Excel a mano.

## Estado actual / próximos pasos

- ✅ FDM: parser de G-code funcional (Cura, con soporte inicial para
  PrusaSlicer/SuperSlicer), motor de reglas conectado a datos reales del
  laboratorio (Creality K1 + PLA/PETG/TPU/ABS).
- ⚠️ Los valores de temperatura/velocidad para PETG, TPU y ABS/ASA son
  genéricos de referencia (marcados en rojo en el Excel) — deben
  confirmarse con la experiencia real del laboratorio.
- 🚧 SLA: detección de formato funcional; la extracción detallada de
  parámetros (exposición, lift, capas base) para Chitubox está iniciada
  pero requiere calibrarse con archivos reales; Lychee y Anycubic aún
  no tienen parser implementado — se necesita un archivo de muestra
  real de cada uno.
- 🔜 Pendiente: guardar historial de revisiones (nombre, propósito,
  resultado) — se agregará con Supabase en la siguiente iteración.
