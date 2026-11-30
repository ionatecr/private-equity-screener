import pandas as pd
import plotly.graph_objects as go
from dash import dcc, html

from src.scoring import scoring

from src.app.tema import estilo_ayuda,estilo_boton, estilo_boton_grande,estilo_kpi,estilo_pagina,estilo_tarjeta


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
    return html.Div(className="kpi",style= estilo_kpi,children=[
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
    return html.Div(className="tarjeta",style= estilo_tarjeta,children=contenido+hijos)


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
