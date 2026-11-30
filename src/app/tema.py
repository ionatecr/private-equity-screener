import plotly.graph_objects as go
import plotly.io as pio

FUENTE="Inter, -apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif"
COLOR_TEXTO="#0f172a"
COLOR_SUAVE="#64748b"
COLOR_BORDE="#e6e8ec"
COLOR_FONDO="#f6f7f9"
COLOR_PRINCIPAL="#2f5bd3"
SOMBRA="0 1px 2px rgba(16, 24, 40, 0.04), 0 1px 3px rgba(16, 24, 40, 0.06)"

COLORES_GRAFICOS=["#2f5bd3","#38bdf8","#12a37b","#f59e0b","#8b5cf6","#ef4444","#64748b","#ec4899"]

estilo_raiz={"fontFamily": FUENTE,"backgroundColor": COLOR_FONDO,"minHeight": "100vh","color": COLOR_TEXTO}
estilo_tarjeta={"backgroundColor": "white","padding": "20px 22px","margin": "16px 0","border": "1px solid "+COLOR_BORDE,"borderRadius": "12px","boxShadow": SOMBRA}
estilo_kpi={"flex": "1","backgroundColor": "white","padding": "16px 18px","border": "1px solid "+COLOR_BORDE,"borderRadius": "12px","boxShadow": SOMBRA}
estilo_boton={"padding": "8px 18px","marginRight": "8px","border": "1px solid "+COLOR_BORDE,"borderRadius": "8px","backgroundColor": "white","color": COLOR_TEXTO,"fontWeight": "500","cursor": "pointer","boxShadow": SOMBRA}
estilo_boton_grande={"display": "inline-block","padding": "12px 26px","backgroundColor": COLOR_PRINCIPAL,"color": "white","borderRadius": "8px","textDecoration": "none","fontWeight": "600","marginTop": "16px","boxShadow": "0 4px 12px rgba(47, 91, 211, 0.25)"}
estilo_pagina={"marginLeft": "64px","padding": "32px 44px 60px 44px"}
estilo_ayuda={"color": COLOR_SUAVE,"fontSize": "13px","margin": "2px 0 12px 0","lineHeight": "1.5"}

eje_x=dict(showgrid=False,zeroline=False,showline=True,linecolor=COLOR_BORDE,ticks="outside",ticklen=4,tickcolor=COLOR_BORDE,tickfont=dict(color="#64748b"),title=dict(font=dict(size=12,color=COLOR_SUAVE)),automargin=True)
eje_y=dict(showgrid=True,gridcolor="#f0f2f5",zeroline=True,zerolinecolor="#d5d9e0",zerolinewidth=1,showline=False,tickfont=dict(color="#64748b"),title=dict(font=dict(size=12,color=COLOR_SUAVE)),automargin=True)

plantilla=go.layout.Template()
plantilla.layout=go.Layout(
    font=dict(family=FUENTE,size=12,color="#334155"),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    colorway=COLORES_GRAFICOS,
    xaxis=eje_x,
    yaxis=eje_y,
    polar=dict(bgcolor="rgba(0,0,0,0)",radialaxis=dict(gridcolor="#eceff3",linecolor="rgba(0,0,0,0)",showline=False),angularaxis=dict(gridcolor="#eceff3",linecolor="#e2e6ec",tickfont=dict(size=12,color="#475569"))),
    hoverlabel=dict(bgcolor="#0f172a",bordercolor="#0f172a",font=dict(family=FUENTE,size=12,color="white")),
    legend=dict(bgcolor="rgba(0,0,0,0)",font=dict(size=12,color="#475569"),itemsizing="constant"),
    margin=dict(l=50,r=20,t=40,b=40),
    bargap=0.3,
    bargroupgap=0.08,
    barcornerradius=6,
    coloraxis=dict(colorbar=dict(outlinewidth=0,thickness=10)),
)
plantilla.layout.annotationdefaults=dict(font=dict(size=13,color=COLOR_TEXTO))
plantilla.data.bar=[go.Bar(marker=dict(line=dict(width=0)))]
plantilla.data.scatter=[go.Scatter(marker=dict(size=8,opacity=0.9,line=dict(width=1.5,color="white")),line=dict(width=2.5))]
plantilla.data.scatterpolar=[go.Scatterpolar(line=dict(width=2),marker=dict(size=5))]
plantilla.data.heatmap=[go.Heatmap(xgap=3,ygap=3,colorbar=dict(outlinewidth=0,thickness=10,tickfont=dict(color="#94a3b8")))]

pio.templates["screener"]=plantilla
pio.templates.default="plotly_white+screener"
