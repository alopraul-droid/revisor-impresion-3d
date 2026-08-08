"""
Panel Admin — edición de la base de conocimiento sin tocar código.

Protegido con una contraseña simple guardada en Streamlit secrets
(ADMIN_PASSWORD). Permite editar cada hoja del Excel de conocimiento
directamente desde el navegador y guardar los cambios.
"""

from pathlib import Path
import pandas as pd
import streamlit as st

from knowledge_base import (
    SHEET_IMPRESORAS,
    SHEET_PARAM_FDM,
    SHEET_PARAM_SLA,
    SHEET_CHECKLIST,
    SHEET_ERRORES,
    SHEET_TIPS,
)

st.set_page_config(page_title="Panel Admin — Base de Conocimiento", page_icon="🛠️", layout="wide")
st.title("🛠️ Panel de administración — Base de conocimiento")
st.caption(
    "Aquí puedes editar impresoras, parámetros, checklist, errores comunes y tips "
    "sin tocar código. Los cambios se reflejan en la app la próxima vez que un "
    "alumno suba un archivo."
)

KB_PATH = Path(__file__).parent.parent / "data" / "plantilla_base_conocimiento_gcode.xlsx"

password = st.text_input("Contraseña de administrador", type="password")
admin_password = st.secrets.get("ADMIN_PASSWORD", "cambiar-esta-clave")

if password != admin_password:
    st.info("Ingresa la contraseña de administrador para editar la base de conocimiento.")
    st.stop()

sheet_names = {
    "Impresoras": SHEET_IMPRESORAS,
    "Parámetros FDM (Material)": SHEET_PARAM_FDM,
    "Parámetros SLA (Resina)": SHEET_PARAM_SLA,
    "Checklist Pre-Impresión": SHEET_CHECKLIST,
    "Errores Comunes": SHEET_ERRORES,
    "Tips y Trucos": SHEET_TIPS,
}

hoja_sel = st.selectbox("Selecciona la sección a editar", list(sheet_names.keys()))
df = pd.read_excel(KB_PATH, sheet_name=sheet_names[hoja_sel])

st.caption("Edita directamente la tabla. Usa el botón '+' para agregar filas nuevas.")
edited_df = st.data_editor(df, num_rows="dynamic", use_container_width=True, key=f"editor_{hoja_sel}")

col1, col2 = st.columns([1, 4])
with col1:
    if st.button("💾 Guardar cambios", use_container_width=True):
        with pd.ExcelWriter(KB_PATH, engine="openpyxl", mode="a", if_sheet_exists="replace") as writer:
            edited_df.to_excel(writer, sheet_name=sheet_names[hoja_sel], index=False)
        st.cache_resource.clear()
        st.success("Cambios guardados correctamente.")
