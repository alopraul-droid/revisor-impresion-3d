"""
knowledge_base.py

Carga la base de conocimiento del laboratorio (parametros, checklist,
errores comunes y tips) desde el archivo Excel y expone métodos simples
para consultarla desde la app y el motor de reglas.

El Excel es la "fuente de verdad": cualquier cambio hecho ahí (o desde el
Panel Admin) se refleja la próxima vez que se recarga la base.
"""

from pathlib import Path
import pandas as pd

SHEET_IMPRESORAS = "Impresoras"
SHEET_PARAM_FDM = "Parámetros FDM (Material)"
SHEET_PARAM_SLA = "Parámetros SLA (Resina)"
SHEET_CHECKLIST = "Checklist Pre-Impresión"
SHEET_ERRORES = "Errores Comunes"
SHEET_TIPS = "Tips y Trucos"

COL_TIPO_IMPRESORA = "Tipo (FDM/SLA)"
COL_MODELO = "Modelo de impresora"


class KnowledgeBase:
    def __init__(self, xlsx_path):
        self.xlsx_path = Path(xlsx_path)
        self.reload()

    def reload(self):
        xls = pd.ExcelFile(self.xlsx_path)
        self.impresoras = pd.read_excel(xls, SHEET_IMPRESORAS)
        self.param_fdm = pd.read_excel(xls, SHEET_PARAM_FDM)
        self.param_sla = pd.read_excel(xls, SHEET_PARAM_SLA)
        self.checklist = pd.read_excel(xls, SHEET_CHECKLIST)
        self.errores = pd.read_excel(xls, SHEET_ERRORES)
        self.tips = pd.read_excel(xls, SHEET_TIPS)

    # ---------------------------------------------------------------
    # Impresoras
    # ---------------------------------------------------------------
    def list_impresoras(self, tipo=None):
        df = self.impresoras.dropna(subset=[COL_MODELO])
        if tipo:
            df = df[df[COL_TIPO_IMPRESORA].astype(str).str.upper() == tipo.upper()]
        return df[COL_MODELO].tolist()

    # ---------------------------------------------------------------
    # Parámetros FDM
    # ---------------------------------------------------------------
    def list_materiales(self, impresora):
        df = self.param_fdm
        matches = df[df["Impresora"].astype(str).str.strip().str.lower() == str(impresora).strip().lower()]
        return matches["Material"].dropna().tolist()

    def get_material_params(self, impresora, material):
        df = self.param_fdm
        row = df[
            (df["Impresora"].astype(str).str.strip().str.lower() == str(impresora).strip().lower())
            & (df["Material"].astype(str).str.strip().str.lower() == str(material).strip().lower())
        ]
        if row.empty:
            return None
        return row.iloc[0].to_dict()

    # ---------------------------------------------------------------
    # Checklist / Errores / Tips (filtrables por tipo de impresión)
    # ---------------------------------------------------------------
    def get_checklist(self, tipo):
        df = self.checklist
        col = "Tipo de impresión (FDM/SLA/Ambos)"
        return df[df[col].astype(str).isin([tipo, "Ambos"])]

    def get_errores(self, tipo):
        df = self.errores
        col = "Tipo de impresión (FDM/SLA/Ambos)"
        return df[df[col].astype(str).isin([tipo, "Ambos"])]

    def get_tips(self, tipo):
        df = self.tips
        col = "Tip de impresión (FDM/SLA/Ambos)"
        return df[df[col].astype(str).isin([tipo, "Ambos"])]

    def get_manual_checklist(self, tipo):
        """Ítems del checklist que NO se pueden detectar automáticamente en el
        archivo y requieren que el alumno los confirme en el formulario.
        Se detectan buscando 'confirmación' o 'manual' en la columna de
        detección — así, si agregas un ítem nuevo marcado igual en el Excel,
        la app genera su casilla de confirmación automáticamente."""
        df = self.get_checklist(tipo)
        col = "Cómo se detecta en el archivo"
        mask = df[col].astype(str).str.contains("confirmaci|manual", case=False, na=False)
        return df[mask]
