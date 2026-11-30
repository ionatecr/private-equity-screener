import pandas as pd
import plotly.graph_objects as go
from dash import dcc, html

from src.scoring import scoring

estilo_tarjeta={"backgroundColor": "white","padding": "15px","margin": "10px 0", "border": "1px solid #dddddd","borderRadius": "5px"}
estilo_kpi= {"flex": "1","backgroundColor": "white","padding": "10px 15px","border": "1px solid #dddddd", "borderRadius": "5px"}
estilo_boton={"padding": "8px 18px","marginRight": "8px","border": "1px solid #cccccc","borderRadius": "5px","backgroundColor": "white","cursor": "pointer"}
estilo_boton_grande={"display": "inline-block","padding": "12px 28px" ,"backgroundColor": "#2f5bd3","color": "white", "borderRadius": "5px","textDecoration": "none","fontWeight": "bold", "marginTop": "10px"}
estilo_pagina ={"marginLeft": "64px", "padding": "20px 30px"}
estilo_ayuda={"color": "#6b7280","fontSize": "13px","margin": "2px 0 10px 0"}


def formato_porcentaje(valor):
    if pd.isna(valor):
        return "-"
    return str(round(valor * 100,1))+" %"


def formato_veces(valor):
    if pd.isna(valor):
        return "-"
    valor=round(valor,1)
    if valor==0:
        valor=0.0
    return str(valor)+"x"


def formato_puntos(valor):
    if pd.isna(valor):
        return "-"
    return str(round(valor * 100, 1))+" puntos"


def formato_millones(valor):
    if pd.isna(valor):
        return "-"
    if abs(valor)>=1000000000:
        return str(round(valor/1000000000,1))+" mil M"
    return str(round(valor/1000000))+" M"


def figura_vacia(mensaje):
    fig=go.Figure()
    fig.add_annotation(text=mensaje,showarrow=False)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(height=300)
    return fig


def kpi(titulo ,valor,nota= ""):
    return html.Div(style= estilo_kpi,children=[
        html.P(titulo, style = {"color": "#6b7280","fontSize": "13px","margin": "0"}),
        html.H2(valor,style ={"margin": "4px 0"}),
        html.P(nota, style={"color": "#6b7280","fontSize": "12px","margin": "0"}),
    ])


def fila_kpis(lista):
    return html.Div(style={"display": "flex" , "gap": "10px"},children =lista)


def tarjeta(titulo,hijos ,subtitulo=""):
    contenido=[html.H3(titulo,style={"margin": "0 0 5px 0"})]
    if subtitulo != "":
        contenido.append(html.P(subtitulo,style=estilo_ayuda))
    return html.Div(style= estilo_tarjeta,children=contenido+hijos)


def seccion(id ,titulo):
    return html.H2(titulo,id= id,style={"margin": "30px 0 0 0"})


def tabla_html(titulos,filas):
    cabecera=[]
    for titulo in titulos:
        cabecera.append(html.Th(titulo))
    cuerpo =[]
    for fila in filas:
        celdas=[]
        for celda in fila:
            celdas.append(html.Td(celda))
        cuerpo.append(html.Tr(celdas))
    return html.Table([html.Thead(html.Tr(cabecera)),html.Tbody(cuerpo)],style ={"width": "100%"})


def crear_pregunta(clave):
    return html.Div(
        style=estilo_tarjeta,
        children=[
            html.P(scoring.PREGUNTAS[clave], style={"fontWeight": "bold", "margin": "0 0 10px 0"}),
            dcc.Slider(min=1, max=5, step=1,value =3,marks={1: "1",2: "2",3: "3",4: "4",5: "5"},id="slider_"+clave),
        ],
    )


def slider_simulador(titulo,id , minimo, maximo,paso,valor):
    return html.Div(children=[
        html.P(titulo,style={"margin": "12px 0 0 0","fontSize": "13px"}),
        dcc.Slider(min= minimo,max= maximo,step=paso,value=valor,marks= None,id=id),
    ])


def logo(ticker,tamano=28):
    if ticker not in scoring.DOMINIOS:
        return html.Span()
    direccion="https://www.google.com/s2/favicons?domain="+scoring.DOMINIOS[ticker]+"&sz=64"
    return html.Img(src=direccion,alt="",style={"width": str(tamano)+"px","height": str(tamano)+"px","marginRight": "10px","verticalAlign": "middle","borderRadius": "4px"})


def enlace_nav(vista,ruta,icono, texto):
    return dcc.Link(
        id= "nav_"+vista,
        href=ruta,
        className="nav-item",
        children=[html.Span(icono, className="nav-icono"),html.Span(texto,className = "nav-texto")],
    )
