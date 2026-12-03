import plotly.graph_objects as go
import plotly.io as pio

FUENTE="Inter, -apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif"
COLOR_TEXTO="#191c1f"
COLOR_SECUNDARIO="#505a63"
COLOR_SUAVE="#8d969e"
COLOR_LINEA="#ececec"
COLOR_FONDO="#ffffff"
COLOR_PRINCIPAL="#494fdf"

COLORES_GRAFICOS=["#494fdf","#00a87e","#2fb5e8","#ec7e00","#b06ee8","#e23b4a","#8d969e","#191c1f"]

estilo_raiz={"fontFamily": FUENTE,"backgroundColor": COLOR_FONDO,"minHeight": "100vh","color": COLOR_TEXTO}
estilo_tarjeta={"padding": "32px 0 8px 0","margin": "0","borderTop": "1px solid "+COLOR_LINEA}
estilo_kpi={"flex": "1","padding": "4px 24px 4px 0","minWidth": "0"}
estilo_boton={"padding": "10px 22px","marginRight": "8px","border": "none","borderRadius": "999px","backgroundColor": "#f4f4f4","color": COLOR_TEXTO,"fontWeight": "500","fontSize": "14px","cursor": "pointer"}
estilo_boton_grande={"display": "inline-block","padding": "16px 34px","backgroundColor": COLOR_TEXTO,"color": "white","borderRadius": "999px","textDecoration": "none","fontWeight": "500","fontSize": "16px","marginTop": "32px"}
estilo_pagina={"maxWidth": "1240px","margin": "0 auto","padding": "112px 40px 96px 40px"}
estilo_ayuda={"color": COLOR_SECUNDARIO,"fontSize": "14px","margin": "4px 0 16px 0","lineHeight": "1.55"}

eje_x=dict(showgrid=False,zeroline=False,showline=False,ticks="",tickfont=dict(color=COLOR_SUAVE,size=11),title=dict(font=dict(size=12,color=COLOR_SUAVE)),automargin=True)
eje_y=dict(showgrid=True,gridcolor="#f2f2f2",zeroline=True,zerolinecolor="#dcdcdc",zerolinewidth=1,showline=False,ticks="",tickfont=dict(color=COLOR_SECUNDARIO,size=11),title=dict(font=dict(size=12,color=COLOR_SUAVE)),automargin=True)

plantilla=go.layout.Template()
plantilla.layout=go.Layout(
    font=dict(family=FUENTE,size=12,color=COLOR_SECUNDARIO),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    colorway=COLORES_GRAFICOS,
    xaxis=eje_x,
    yaxis=eje_y,
    polar=dict(bgcolor="rgba(0,0,0,0)",radialaxis=dict(gridcolor="#efefef",linecolor="rgba(0,0,0,0)",showline=False,showticklabels=False),angularaxis=dict(gridcolor="#efefef",linecolor="#e4e4e4",tickfont=dict(size=12,color=COLOR_SECUNDARIO))),
    hoverlabel=dict(bgcolor=COLOR_TEXTO,bordercolor=COLOR_TEXTO,font=dict(family=FUENTE,size=13,color="white")),
    legend=dict(bgcolor="rgba(0,0,0,0)",font=dict(size=12,color=COLOR_SECUNDARIO),itemsizing="constant"),
    margin=dict(l=40,r=16,t=36,b=36),
    bargap=0.35,
    bargroupgap=0.1,
    barcornerradius=8,
    hovermode="closest",
)
plantilla.layout.annotationdefaults=dict(font=dict(size=13,color=COLOR_TEXTO))
plantilla.data.bar=[go.Bar(marker=dict(line=dict(width=0)))]
plantilla.data.scatter=[go.Scatter(marker=dict(size=8,opacity=0.9,line=dict(width=1.5,color="white")),line=dict(width=2.5))]
plantilla.data.scatterpolar=[go.Scatterpolar(line=dict(width=2),marker=dict(size=5))]
plantilla.data.heatmap=[go.Heatmap(xgap=4,ygap=4,colorbar=dict(outlinewidth=0,thickness=8,tickfont=dict(color=COLOR_SUAVE)))]

pio.templates["screener"]=plantilla
pio.templates.default="plotly_white+screener"
