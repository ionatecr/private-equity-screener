from pathlib import Path

import pandas as pd

from src.scoring import scoring

CARPETA_DATOS=Path(__file__).resolve().parents[2]/"data"

ratios=scoring.poner_sector(pd.read_csv(CARPETA_DATOS/"ratios.csv"))
predicciones=pd.read_csv(CARPETA_DATOS/"predicciones.csv")
metricas =pd.read_csv(CARPETA_DATOS/"metricas_modelos.csv")
detalle_modelos =pd.read_csv(CARPETA_DATOS/"backtest_modelos.csv")

YEAR_DATOS =scoring.ultimo_year_completo(ratios)
TIPO_INTERES=0.07

NOMBRES_CRITERIOS={
    "crecimiento_ingresos": "Crecimiento",
    "margen_ebitda": "Margen EBITDA" ,
    "conversion_caja": "Conversión de caja",
    "deuda_neta_ebitda": "Deuda neta / EBITDA",
    "capex_ventas": "Capex / ventas",
    "ingresos": "Tamaño",
}

NOMBRES_CORTOS ={
    "crecimiento_ingresos": "Crecimiento",
    "margen_ebitda": "Margen",
    "conversion_caja": "Caja",
    "deuda_neta_ebitda": "Deuda baja",
    "capex_ventas": "Capex bajo",
    "ingresos": "Tamaño",
}

COLORES={
    "crecimiento_ingresos": "#2f5bd3",
    "margen_ebitda": "#38bdf8",
    "conversion_caja": "#12a37b",
    "deuda_neta_ebitda": "#f59e0b",
    "capex_ventas": "#8b5cf6",
    "ingresos": "#94a3b8",
}

OBJETIVOS_MODELOS={
    "margen_ebitda": ["el margen EBITDA", 0.05,"5 puntos"],
    "crecimiento_ingresos": ["el crecimiento de ingresos",0.10,"10 puntos"],
}

empresas =ratios[["ticker","nombre"]].drop_duplicates("ticker").sort_values("ticker")

sectores =sorted(ratios["sector"].unique())
options_sectores=[]
for sector in sectores:
    options_sectores.append({"label": sector,"value": sector})

options_tesis =[
    {"label": "Tesis Value","value": "Value"},
    {"label": "Tesis Growth","value": "Growth"},
    {"label": "Mi tesis","value": "Mi tesis"},
]

options_top = [
    {"label": "Top 10","value": 10},
    {"label": "Top 20" ,"value": 20},
    {"label": "Top 40", "value": 40},
    {"label": "Todas","value": 100},
]
