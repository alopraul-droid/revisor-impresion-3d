"""
app.py — Revisor de archivos de impresión 3D (Laboratorio de Prototipado)

Flujo:
1. El alumno elige el tipo de impresión (FDM/SLA) — esto ajusta en vivo
   qué impresoras, materiales y confirmaciones de checklist se muestran.
2. Indica su nombre, propósito de la impresión y sube su archivo.
3. La app extrae los parámetros del archivo y los compara contra la base
   de conocimiento (plantilla Excel), y evalúa las confirmaciones manuales
   del checklist (cosas que no se pueden leer directamente del archivo).
"""

from pathlib import Path
import streamlit as st

from knowledge_base import KnowledgeBase
from fdm_parser import parse_fdm_gcode
from sla_parser import parse_sla_file
from rules_engine import evaluate_fdm, evaluate_manual_checklist, CRITICO, ADVERTENCIA, INFORMATIVO
from report_generator import generate_report_pdf

st.set_page_config(
    page_title="Revisor de Impresión 3D — Laboratorio de Prototipado",
    page_icon="🖨️",
    layout="centered",
)

KB_PATH = Path(__file__).parent / "data" / "plantilla_base_conocimiento_gcode.xlsx"


@st.cache_resource
def load_kb():
    return KnowledgeBase(KB_PATH)


kb = load_kb()

st.title("🖨️ Revisor de archivos de impresión 3D")
st.caption(
    "Laboratorio de Prototipado — Sube tu archivo antes de imprimir para "
    "validar parámetros y evitar errores comunes."
)

# El tipo de impresión va FUERA del form para que el resto de los campos
# (impresora, material, checklist) se actualicen al instante al cambiarlo.
tipo_impresion = st.selectbox("Tipo de impresión", ["FDM", "SLA"])
manual_checklist_df = kb.get_manual_checklist(tipo_impresion)

with st.form("revision_form"):
    nombre = st.text_input("Nombre del alumno")
    proposito = st.text_input(
        "Propósito de la impresión",
        placeholder="Ej. pieza funcional, prototipo rápido, pieza estética...",
    )

    if tipo_impresion == "FDM":
        impresoras = kb.list_impresoras(tipo="FDM")
        impresora = st.selectbox("Impresora", impresoras) if impresoras else st.text_input("Impresora")
        materiales = kb.list_materiales(impresora) if impresora else []
        material = st.selectbox("Material", materiales) if materiales else st.text_input("Material")
        archivo = st.file_uploader("Archivo G-code", type=["gcode", "gco", "g"])
    else:
        impresoras = kb.list_impresoras(tipo="SLA")
        impresora = st.selectbox("Impresora", impresoras) if impresoras else st.text_input("Impresora")
        material = st.text_input("Resina utilizada")
        archivo = st.file_uploader(
            "Archivo de impresión SLA",
            type=["ctb", "cbddlp", "lys", "pwmx", "pwma", "pw0"],
        )

    st.markdown(f"**Confirmaciones previas ({tipo_impresion})**")
    if manual_checklist_df.empty:
        st.caption("No hay confirmaciones manuales registradas para este tipo de impresión.")
    confirmaciones = {}
    for _, row in manual_checklist_df.iterrows():
        paso = row["Paso / verificación"]
        confirmaciones[paso] = st.checkbox(paso)

    submitted = st.form_submit_button("Analizar archivo", use_container_width=True)

if submitted:
    if not archivo:
        st.error("Debes subir un archivo para poder analizarlo.")
    elif not nombre or not proposito:
        st.error("Completa tu nombre y el propósito de la impresión.")
    else:
        file_bytes = archivo.read()
        st.divider()
        st.subheader(f"Resultado del análisis — {archivo.name}")

        findings = []
        parametros_detectados = {}

        if tipo_impresion == "FDM":
            gdata = parse_fdm_gcode(file_bytes)

            col1, col2, col3 = st.columns(3)
            col1.metric("Temp. extrusor", f"{gdata.extruder_temp or '—'} °C")
            col2.metric("Temp. cama", f"{gdata.bed_temp or '—'} °C")
            col3.metric("Altura de capa", f"{gdata.layer_height or '—'} mm")
            st.caption(f"Slicer detectado: {gdata.slicer}")

            findings = evaluate_fdm(gdata, kb, impresora, material)

            parametros_detectados = {
                "Slicer detectado": gdata.slicer,
                "Temp. extrusor (°C)": gdata.extruder_temp,
                "Temp. cama (°C)": gdata.bed_temp,
                "Altura de capa (mm)": gdata.layer_height,
                "Diámetro de boquilla (mm)": gdata.nozzle_diameter,
                "Velocidad de impresión (mm/s)": gdata.print_speed_mm_s,
                "Velocidad primera capa (mm/s)": gdata.first_layer_speed_mm_s,
                "Distancia de retracción (mm)": gdata.retraction_distance,
                "Velocidad ventilador (%)": gdata.fan_speed_percent,
                "Línea de purga detectada": "Sí" if gdata.has_prime_line else "No",
                "Soportes detectados": "Sí" if gdata.has_supports else "No",
                "Tiempo estimado (min)": gdata.estimated_print_time_min,
            }

        else:
            sdata = parse_sla_file(file_bytes, archivo.name)
            st.info(f"Formato detectado: {sdata.format_detected}")
            for w in sdata.parse_warnings:
                st.warning(w)
            st.info(
                "El análisis automático de parámetros SLA (exposición, lift, capas base, "
                "islas sin soporte) está en desarrollo — se necesitan archivos reales del "
                "laboratorio para calibrar el lector de cada formato. Por ahora la validación "
                "de estos aspectos depende de tus confirmaciones arriba."
            )
            parametros_detectados = {"Formato detectado": sdata.format_detected}

        findings += evaluate_manual_checklist(manual_checklist_df, confirmaciones)

        criticos = [f for f in findings if f.severidad == CRITICO]
        advertencias = [f for f in findings if f.severidad == ADVERTENCIA]
        informativos = [f for f in findings if f.severidad == INFORMATIVO]

        if criticos:
            st.error(f"❌ {len(criticos)} problema(s) crítico(s) — no se recomienda imprimir sin corregir:")
            for f in criticos:
                st.markdown(f"- 🔴 **{f.mensaje}**")

        if advertencias:
            st.warning(f"⚠️ {len(advertencias)} advertencia(s) a revisar:")
            for f in advertencias:
                st.markdown(f"- 🟡 {f.mensaje}")

        if informativos:
            for f in informativos:
                st.markdown(f"- ℹ️ {f.mensaje}")

        if not criticos and not advertencias:
            st.success("✅ No se detectaron problemas evidentes en los parámetros analizados.")

        pdf_bytes = generate_report_pdf(
            nombre=nombre,
            proposito=proposito,
            tipo_impresion=tipo_impresion,
            impresora=impresora,
            material=material,
            nombre_archivo=archivo.name,
            findings=findings,
            parametros_detectados=parametros_detectados,
        )
        nombre_reporte = f"reporte_{nombre.strip().replace(' ', '_')}_{archivo.name}.pdf"
        st.download_button(
            "📄 Descargar reporte de esta revisión (PDF)",
            data=pdf_bytes,
            file_name=nombre_reporte,
            mime="application/pdf",
            use_container_width=True,
        )
        st.caption(
            "Puedes guardar este PDF o abrirlo e imprimirlo (Ctrl+P / Cmd+P) como constancia "
            "de la revisión antes de imprimir tu pieza."
        )

        with st.expander("💡 Tips relacionados"):
            tips_df = kb.get_tips(tipo_impresion)
            if tips_df.empty:
                st.write("Sin tips registrados aún para este tipo de impresión.")
            else:
                tip_col = [c for c in tips_df.columns if "Tip / recomendación" in c][0]
                cat_col = [c for c in tips_df.columns if "Categoría" in c][0]
                for _, row in tips_df.iterrows():
                    st.markdown(f"**{row[cat_col]}** — {row[tip_col]}")

st.divider()
with st.expander("📋 Ver checklist completo del laboratorio"):
    st.dataframe(kb.get_checklist(tipo_impresion), use_container_width=True, hide_index=True)
