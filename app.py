import base64
import io
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input,Output,State, ctx,dcc, html
from plotly.subplots import make_subplots

import scoring
from api import crear_api
from ratios import calcular_ratios

CARPETA_DATOS = Path(__file__).resolve().parent/"Datos"

ratios=scoring.poner_sector(pd.read_csv(CARPETA_DATOS/"ratios.csv"))
#print(ratios)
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

estilo_tarjeta={"backgroundColor": "white","padding": "15px","margin": "10px 0", "border": "1px solid #dddddd","borderRadius": "5px"}
estilo_kpi= {"flex": "1","backgroundColor": "white","padding": "10px 15px","border": "1px solid #dddddd", "borderRadius": "5px"}
estilo_boton={"padding": "8px 18px","marginRight": "8px","border": "1px solid #cccccc","borderRadius": "5px","backgroundColor": "white","cursor": "pointer"}
estilo_boton_grande={"display": "inline-block","padding": "12px 28px" ,"backgroundColor": "#2f5bd3","color": "white", "borderRadius": "5px","textDecoration": "none","fontWeight": "bold", "marginTop": "10px"}
estilo_pagina ={"marginLeft": "64px", "padding": "20px 30px"}
estilo_ayuda={"color": "#6b7280","fontSize": "13px","margin": "2px 0 10px 0"}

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


def fila_de_empresa(df):
    if YEAR_DATOS in list(df["year"]):
        return df[df["year"] ==YEAR_DATOS].iloc[0]
    return df[df["year"] == df["year"].max()].iloc[0]


def ticker_de_url(pathname):
    if pathname is None:
        return None
    if not pathname.startswith("/empresa/"):
        return None
    ticker=pathname.split("/")[2].upper()
    if ticker in list(ratios["ticker"]):
        return ticker
    return None


def vista_de_url(pathname):
    if pathname is None or pathname=="/":
        return "test"
    if pathname.startswith("/empresa/"):
        return "empresa"
    for vista in ["ranking","modelos","comparar", "csv"]:
        if pathname=="/"+vista:
            return vista
    return "test"


def enlace_nav(vista,ruta,icono, texto):
    return dcc.Link(
        id= "nav_"+vista,
        href=ruta,
        className="nav-item",
        children=[html.Span(icono, className="nav-icono"),html.Span(texto,className = "nav-texto")],
    )


def aciertos(objetivo,modelo):
    df=detalle_modelos[(detalle_modelos["objetivo"]==objetivo) & (detalle_modelos["modelo"]==modelo)]
    margen=OBJETIVOS_MODELOS[objetivo][1]
    acierta=0
    for i in range(len(df)):
        if abs(df["real"].iloc[i]-df["prediccion"].iloc[i])<=margen:
            acierta=acierta+1
    return acierta/len(df)


def mejor_modelo(objetivo):
    df=metricas[metricas["objetivo"]==objetivo]
    return df.sort_values("MAE").iloc[0]["modelo"]


def bloque_modelo(objetivo):
    mejor=mejor_modelo(objetivo)
    nombre=OBJETIVOS_MODELOS[objetivo][0]
    margen=OBJETIVOS_MODELOS[objetivo][2]
    df=metricas[metricas["objetivo"]==objetivo]
    ingenuo= df[df["modelo"]=="Igual que este año"]["MAE"].iloc[0]
    mae_mejor= df[df["modelo"]==mejor]["MAE"].iloc[0]
    if mejor=="Igual que este año":
        frase="Ningún modelo mejora a suponer que el año que viene será igual que este, así que la herramienta usa esa predicción."
    else:
        mejora = (ingenuo-mae_mejor)/ingenuo
        frase="Gana "+mejor+": se equivoca un "+str(round(mejora * 100))+" % menos que suponer que el año que viene será igual que este."
    tarjetas= [kpi("Aciertos del modelo elegido",str(round(aciertos(objetivo,mejor) * 100))+" %","con "+mejor+", a menos de "+margen+" del dato real")]
    if mejor!="Igual que este año":
        tarjetas.append(kpi("Aciertos del modelo sencillo", str(round(aciertos(objetivo, "Igual que este año") * 100))+" %", "suponer que el año que viene es igual que este"))
    return html.Div(children=[
        html.H4("Predecir "+nombre,style ={"margin": "15px 0 5px 0"}),
        html.P(frase),
        fila_kpis(tarjetas),
    ])


def figura_real_prediccion():
    fig=make_subplots(rows=1, cols=2 ,subplot_titles = ["Margen EBITDA","Crecimiento de ingresos"])
    objetivos=list(OBJETIVOS_MODELOS)
    for i in range(len(objetivos)):
        mejor =mejor_modelo(objetivos[i])
        df=detalle_modelos[(detalle_modelos["objetivo"]==objetivos[i]) & (detalle_modelos["modelo"]==mejor)]
        fig.add_trace(go.Scatter(x= df["real"] * 100,y = df["prediccion"] * 100,text=df["ticker"], mode="markers",marker_color="#1f77b4",showlegend=False),row=1, col=i+1)
        minimo=min(df["real"].min(),df["prediccion"].min()) * 100
        maximo=max(df["real"].max(), df["prediccion"].max()) * 100
        fig.add_trace(go.Scatter(x=[minimo,maximo],y=[minimo, maximo],mode="lines",line= dict(color= "#999999",dash= "dash") ,showlegend = False), row=1,col = i+1)
        fig.update_xaxes(title_text="Dato real (%)" , row=1,col=i+1)
    fig.update_yaxes(title_text = "Predicción (%)",row = 1,col=1)
    fig.update_layout(height=420)
    return fig


def simular_operacion(ebitda0,ingresos0,crecimiento, margen,conversion,entrada, apalancamiento , salida,years):
    equity=ebitda0 * (entrada-apalancamiento)
    deuda =ebitda0 * apalancamiento
    caja_acumulada=0
    ingresos= ingresos0
    ebitda=ebitda0
    ebitdas = [ebitda0]
    deudas=[deuda]
    for year in range(years):
        ingresos=ingresos * (1+crecimiento)
        ebitda=ingresos * margen
        caja_libre=ebitda * conversion-deuda * TIPO_INTERES
        if caja_libre>0:
            pago=min(caja_libre ,deuda)
            deuda=deuda-pago
            caja_acumulada=caja_acumulada+caja_libre-pago
        else:
            deuda=deuda-caja_libre
        ebitdas.append(ebitda)
        deudas.append(deuda)
    equity_salida= ebitda * salida-deuda+caja_acumulada
    return equity, equity_salida,ebitdas,deudas


vista_test=html.Div(
    id="vista_test",
    style={"display": "none"},
    children=[
        html.H1("Cuéntanos tu tesis de inversión"),
        html.P("Responde al test y ordenamos las empresas según lo bien que encajan con tu tesis. Podrás rehacerlo cuando quieras desde la barra lateral.", style=estilo_ayuda),
        html.Div(children=[
            html.Span("Punto de partida: "),
            html.Button("Value",id = "boton_value", n_clicks= 0,style=estilo_boton),
            html.Button("Growth",id= "boton_growth",n_clicks=0,style=estilo_boton),
            html.Button("Neutra",id= "boton_neutra" ,n_clicks= 0,style=estilo_boton),
        ]),
        html.Div(
            style={"display": "flex" ,"gap": "20px","marginTop": "10px"},
            children=[
                html.Div(style={"flex": "2"},children= [crear_pregunta(clave) for clave in scoring.PREGUNTAS]),
                html.Div(style={"flex": "1"} , children=[tarjeta("Pesos resultantes" ,[html.Div(id="resumen_pesos")], "Así se reparte la importancia entre los criterios.")]),
            ],
        ),
        dcc.Link("Ver mi ranking →",href="/ranking",style=estilo_boton_grande),
    ],
)

vista_ranking=html.Div(
    id = "vista_ranking",
    style={"display": "none"},
    children=[
        html.H1("Tu ranking de empresas"),
        html.P(id="texto_ranking",style=estilo_ayuda),
        tarjeta("Filtros",[
            html.Div(style={"display": "flex","gap": "20px","alignItems": "center"} , children =[
                html.Div(style={"width": "350px"},children=dcc.Dropdown(options=options_sectores, multi=True, placeholder= "Todos los sectores", id="filtro_sector")),
                dcc.Checklist(options =[{"label": " Excluir las que superan mi deuda máxima","value": "excluir"}],value=[],id= "filtro_deuda"),
                html.Div(style={"width": "150px"} , children=dcc.Dropdown(options=options_top,value = 20, clearable=False,id="filtro_top")),
            ]) ,
        ]),
        html.Div(id="kpis_ranking"),
        tarjeta("Empresas ordenadas de mayor a menor score",[html.Div(id = "tabla_ranking")],"Haz clic en una empresa para abrir su ficha."),
        tarjeta("Por qué puntúan las mejores",[dcc.Graph(id="figura_aportes")], "Cuánto suma cada criterio al score de las 10 primeras con tu tesis."),
        html.Div(
            style={"display": "flex","gap": "15px"},
            children=[
                html.Div(style={"flex": "1" , "minWidth": "0"}, children=[tarjeta("Mapa de empresas",[dcc.Graph(id="figura_mapa")],"Crecimiento frente a margen EBITDA. Cuanto más grande y más oscuro el punto, mayor score.")]),
                html.Div(style={"flex": "1","minWidth": "0"},children=[tarjeta("Score medio por sector" , [dcc.Graph(id="figura_sectores")],"Entre paréntesis, el número de empresas del sector.")]),
            ],
        ),
    ],
)

vista_empresa=html.Div(
    id="vista_empresa",
    style={"display": "none"},
    children=[
        html.Div(id="ficha_cabecera"),
        html.Div(
            style={"display": "flex","gap": "15px"},
            children=[
                html.Div(style={"flex": "1"},children=[tarjeta("Perfil frente al universo",[dcc.Graph(id="figura_radar")], "Percentil de cada criterio: 100 es la mejor del universo.")]),
                html.Div(style ={"flex": "1"},children=[tarjeta("Comprobaciones",[html.Div(id="lista_checks")],"Resumen de fortalezas y riesgos con tu tesis.")]),
            ],
        ),
        tarjeta("Rendimiento pasado",[html.Div(id="kpis_pasado"), dcc.Graph(id= "figura_historico")],"Ingresos y margen EBITDA de los últimos años."),
        tarjeta("Crecimiento futuro",[html.Div(id= "kpis_futuro")],"Previsión del año siguiente con los modelos de la sección Modelos.") ,
        tarjeta("Salud financiera", [html.Div(id="kpis_salud"),dcc.Graph(id="figura_salud")],"Deuda, caja generada e inversión.") ,
        tarjeta("Frente a su sector",[dcc.Graph(id="figura_sector")],"La empresa, la mediana de su sector y la mediana de todo el universo.") ,
        tarjeta("Evolución de su puesto",[html.P(id = "texto_puesto"), dcc.Graph(id="figura_puesto")],"Puesto que habría tenido cada año con tu tesis. El 1 es el mejor."),
        tarjeta("Encaje con tu tesis",[dcc.Graph(id = "figura_encaje"),html.Div(id="tabla_tesis")], "Dónde puntúa mejor y cómo cambia su puesto según la tesis."),
        tarjeta(
            "Simulador de operación" ,
            [
                html.Div(
                    style={"display": "flex" , "gap": "30px"},
                    children=[
                        html.Div(style={"flex": "1"},children=[
                            slider_simulador("Crecimiento anual de ingresos (%)","sim_crecimiento",-10,40, 1,10),
                            slider_simulador("Margen EBITDA (%)","sim_margen", 0 , 80, 1 ,20),
                            slider_simulador("Conversión de caja (%)","sim_conversion", 0,100,5,60),
                            slider_simulador("Múltiplo de entrada (EV / EBITDA)", "sim_entrada",4,25, 0.5,12),
                            slider_simulador("Deuda de entrada (x EBITDA)", "sim_apalancamiento",0,7,0.5,4),
                            slider_simulador("Múltiplo de salida (EV / EBITDA)", "sim_salida",4,25,0.5, 12),
                            slider_simulador("Años de inversión","sim_years", 3,10,1, 5) ,
                        ]),
                        html.Div(style = {"flex": "2"},children= [html.Div(id="kpis_simulador"),dcc.Graph(id= "figura_simulador"),html.P(id="texto_simulador",style=estilo_ayuda)]) ,
                    ],
                ),
            ],
            "Qué pasaría si un fondo comprara la empresa con tus hipótesis. Es una simulación sencilla: los intereses son el "+str(round(TIPO_INTERES * 100))+" % de la deuda y no hay comisiones.",
        ),
    ],
)

vista_modelos =html.Div(
    id="vista_modelos",
    style={"display": "none"},
    children=[
        html.H1("¿Cuánto podemos fiarnos de los modelos?"),
        html.P("Tres pasos para comprobarlo: cómo se prueba, si aciertan las predicciones y si habría funcionado tu tesis.",style= estilo_ayuda),
        tarjeta("Paso 1 · Cómo se prueba",[
            html.P("Los modelos se entrenan con los años anteriores y se prueban en los últimos tres, que no han visto. Después se compara lo que predijeron con lo que pasó de verdad."),
            html.P("El rival a batir es el modelo sencillo: suponer que el año que viene será igual que este."),
        ]),
        tarjeta("Paso 2 · ¿Aciertan las predicciones?",[
            bloque_modelo("margen_ebitda"),
            bloque_modelo("crecimiento_ingresos") ,
            html.H4("Predicción frente a realidad",style={"margin": "20px 0 5px 0"}),
            html.P("Cada punto es una empresa y un año. Cuanto más cerca de la línea, más acierta.",style=estilo_ayuda),
            dcc.Graph(figure =figura_real_prediccion()),
            html.Details([html.Summary("Ver métricas técnicas (MAE, RMSE y R²)"),html.Div(id="tabla_metricas")]),
        ]),
        tarjeta("Paso 3 · ¿Habría funcionado tu tesis?",[html.Div(id="texto_backtest"),html.Div(id="kpis_backtest"),dcc.Graph(id="figura_backtest")],"Cada año se eligen las 10 mejores empresas con tu tesis y se mira qué pasó al año siguiente, frente a la mediana de todas."),
    ],
)

vista_comparar= html.Div(
    id="vista_comparar",
    style= {"display": "none"} ,
    children=[
        html.H1("Comparar tesis"),
        html.P("Mira cómo cambia el orden de las empresas con otra tesis.",style=estilo_ayuda),
        html.Div(style={"display": "flex", "gap": "20px"},children=[
            html.Div(style= {"width": "250px"},children=dcc.Dropdown(options=options_tesis,value="Value",clearable=False,id="dropdown_tesis_1")),
            html.Div(style={"width": "250px"},children=dcc.Dropdown(options=options_tesis,value="Growth",clearable= False,id="dropdown_tesis_2")),
        ]),
        html.Div(id= "texto_comparar", style={"marginTop": "15px"}),
        dcc.Graph(id="figura_comparar"),
    ],
)

vista_csv=html.Div(
    id= "vista_csv",
    style={"display": "none"},
    children=[
        html.H1("Tus empresas"),
        html.P("Sube un CSV con tus empresas privadas (columnas: ticker, nombre, year, ingresos, ebit, amortizacion, capex, flujo_operativo, caja, deuda) y se puntúan junto a las cotizadas con tu tesis.",style=estilo_ayuda),
        dcc.Upload(
            id= "subir_csv",
            children=html.Div(["Arrastra aquí tu CSV o ",html.A("elígelo")]),
            style={"width": "100%", "height": "60px", "lineHeight": "60px", "borderWidth": "1px","borderStyle": "dashed","borderRadius": "5px", "textAlign": "center" ,"backgroundColor": "white"},
        ),
        html.P(["¿No tienes uno? ", html.A("Descarga la plantilla",href= "/assets/plantilla_privadas.csv" ,download="plantilla_privadas.csv")]),
        html.Div(id= "resultado_csv"),
    ],
)

app=Dash(__name__)
server=app.server

crear_api(server)

app.layout=html.Div(
    style={"fontFamily": "Arial","backgroundColor": "#f2f2f2","minHeight": "100vh"},
    children=[
        dcc.Location(id= "url", refresh = False),
        dcc.Store(id="tesis_actual"),
        html.Div(
            className="nav-lateral",
            children=[
                html.Div(className="nav-logo", children= [html.Span("PE",className="nav-icono"),html.Span("Private Equity Screener",className="nav-texto")]) ,
                enlace_nav("test","/","✎", "Rehacer el test"),
                enlace_nav("ranking","/ranking","☰","Ranking de empresas"),
                enlace_nav("modelos","/modelos", "∿", "Modelos y backtest"),
                enlace_nav("comparar","/comparar","⇄","Comparar tesis"),
                enlace_nav("csv","/csv","⇪","Tus empresas"),
            ],
        ),
        html.Div(
            style = estilo_pagina,
            children= [vista_test, vista_ranking,vista_empresa,vista_modelos,vista_comparar,vista_csv],
        ),
    ],
)


VISTAS= ["test","ranking" , "empresa","modelos","comparar","csv"]
ENLACES=["test", "ranking","modelos", "comparar","csv"]


@app.callback(
    [Output("vista_"+vista,"style") for vista in VISTAS]+[Output("nav_"+enlace,"className") for enlace in ENLACES],
    Input("url","pathname"),
)
def mostrar_vista(pathname):
    actual=vista_de_url(pathname)
    estilos=[]
    for vista in VISTAS:
        if vista==actual:
            estilos.append({"display": "block"})
        else:
            estilos.append({"display": "none"})
    resaltado=actual
    if actual=="empresa":
        resaltado= "ranking"
    clases =[]
    for enlace in ENLACES:
        if enlace == resaltado:
            clases.append("nav-item nav-item-activo")
        else:
            clases.append("nav-item")
    return estilos+clases


@app.callback(
    Output("slider_crecimiento","value"),
    Output("slider_caja" ,"value"),
    Output("slider_deuda","value"),
    Output("slider_capex", "value"),
    Output("slider_tamano", "value"),
    Output("slider_horizonte","value"),
    Input("boton_value","n_clicks"),
    Input("boton_growth","n_clicks"),
    Input("boton_neutra", "n_clicks"),
    prevent_initial_call = True,
)
def elegir_tesis(n_value, n_growth,n_neutra):
    if ctx.triggered_id=="boton_value":
        respuestas=scoring.TESIS["Value"]
    elif ctx.triggered_id== "boton_growth":
        respuestas=scoring.TESIS["Growth"]
    else:
        respuestas= {"crecimiento": 3, "caja": 3,"deuda": 3,"capex": 3,"tamano": 3,"horizonte": 3}
    return respuestas["crecimiento"],respuestas["caja"] ,respuestas["deuda"],respuestas["capex"],respuestas["tamano"], respuestas["horizonte"]


@app.callback(
    Output("tesis_actual","data"),
    Output("resumen_pesos","children"),
    Input("slider_crecimiento","value"),
    Input("slider_caja","value"),
    Input("slider_deuda","value"),
    Input("slider_capex","value") ,
    Input("slider_tamano","value"),
    Input("slider_horizonte", "value"),
    Input("filtro_sector" ,"value"),
    Input("filtro_deuda","value"),
)
def guardar_tesis(crecimiento, caja,deuda,capex,tamano,horizonte, sectores_elegidos ,excluir):
    respuestas={"crecimiento": crecimiento, "caja": caja,"deuda": deuda , "capex": capex,"tamano": tamano,"horizonte": horizonte}
    pesos=scoring.test_a_pesos(respuestas)
    umbrales = scoring.test_a_umbrales(respuestas)
    datos ={
        "respuestas": respuestas,
        "pesos": pesos,
        "umbrales": umbrales,
        "sectores": sectores_elegidos,
        "excluir": "excluir" in excluir,
    }
    resumen= []
    for criterio in pesos:
        porcentaje=round(pesos[criterio] * 100)
        resumen.append(html.Div(style={"display": "flex","alignItems": "center", "margin": "6px 0"}, children =[
            html.Span(NOMBRES_CRITERIOS[criterio], style={"width": "140px","fontSize": "13px"}),
            html.Div(style={"flex": "1","height": "8px","backgroundColor": "#e5e9f0"},children= html.Div(style={"width": str(porcentaje)+"%","height": "8px" , "backgroundColor": COLORES[criterio]})),
            html.Span(str(porcentaje)+" %",style={"width": "45px","textAlign": "right","fontWeight": "bold"}) ,
        ]))
    return datos,resumen


@app.callback(
    Output("texto_ranking", "children"),
    Output("kpis_ranking", "children"),
    Output("tabla_ranking","children"),
    Output("figura_aportes","figure"),
    Output("figura_mapa","figure"),
    Output("figura_sectores","figure"),
    Input("tesis_actual" ,"data") ,
    Input("filtro_top","value"),
)
def actualizar_ranking(datos , top):
    if datos is None:
        vacio=figura_vacia("")
        return "",[],"", vacio,vacio,vacio
    universo=ratios
    if datos["sectores"] is not None and len(datos["sectores"]) > 0:
        universo= ratios[ratios["sector"].isin(datos["sectores"])]
    ranking=scoring.puntuar(universo, datos["pesos"], datos["umbrales"],YEAR_DATOS)
    if datos["excluir"]:
        ranking = ranking[ranking["cumple_deuda"]].copy()
        ranking["ranking"]=range(1,len(ranking)+1)
    if len(ranking)==0:
        vacio=figura_vacia("")
        return "Ninguna empresa cumple los filtros.", [], "",vacio,vacio, vacio
    mejores= ranking.head(top)
    primera=ranking.iloc[0]
    cumplen=0
    for c in ranking["cumple_deuda"]:
        if c==True:
            cumplen = cumplen+1
    texto="Con tu tesis, las empresas que mejor encajan son "+ranking["ticker"].iloc[0]
    if len(ranking)>2:
        texto =texto+", "+ranking["ticker"].iloc[1]+" y "+ranking["ticker"].iloc[2]
    texto=texto+". Datos de la SEC, año "+str(YEAR_DATOS)+"."
    tarjetas=fila_kpis([
        kpi("Empresas analizadas",str(len(ranking)),"año "+str(YEAR_DATOS)),
        kpi("Mejor encaje", primera["ticker"] ,primera["nombre"]),
        kpi("Score del líder",str(primera["score"]),"sobre 100"),
        kpi("Cumplen tu deuda máxima",str(cumplen)+" / "+str(len(ranking)),"máximo "+formato_veces(datos["umbrales"]["deuda_maxima"])+" EBITDA"),
    ])
    filas= [html.Thead(html.Tr([html.Th("#"), html.Th("Empresa") , html.Th("Sector"),html.Th("Score"), html.Th("Crecimiento"),html.Th("Margen EBITDA"), html.Th("Deuda neta / EBITDA"), html.Th("Deuda"),html.Th("")]))]
    cuerpo=[]
    for i in range(len(mejores)):
        fila=mejores.iloc[i]
        if fila["cumple_deuda"]:
            deuda_texto="Cumple"
        else:
            deuda_texto ="Excede"
        cuerpo.append(html.Tr([
            html.Td(str(fila["ranking"])),
            html.Td([dcc.Link(fila["ticker"], href= "/empresa/"+fila["ticker"] , style={"fontWeight": "bold"}),html.Div(fila["nombre"], style =estilo_ayuda)]),
            html.Td(fila["sector"]),
            html.Td(html.B(str(fila["score"]))),
            html.Td(formato_porcentaje(fila["crecimiento_ingresos"])) ,
            html.Td(formato_porcentaje(fila["margen_ebitda"])),
            html.Td(formato_veces(fila["deuda_neta_ebitda"])) ,
            html.Td(deuda_texto),
            html.Td(dcc.Link("Ver ficha →",href="/empresa/"+fila["ticker"])),
        ]))
    filas.append(html.Tbody(cuerpo))
    primeras=ranking.head(10)
    aportes = go.Figure()
    for criterio in NOMBRES_CRITERIOS:
        aportes.add_trace(go.Bar(y=primeras["ticker"], x=primeras["aporte_"+criterio],name=NOMBRES_CRITERIOS[criterio],orientation="h",marker_color=COLORES[criterio]))
    aportes.update_layout(barmode="stack",height=440,legend=dict(orientation="h",y=1.12))
    aportes.update_yaxes(autorange="reversed")
    aportes.update_xaxes(title ="Puntos de score")
    mapa=go.Figure()
    mapa.add_trace(go.Scatter(x=ranking["crecimiento_ingresos"] * 100,y= ranking["margen_ebitda"] * 100 ,text=ranking["ticker"],mode="markers",marker=dict(size=ranking["score"]/4+4, color=ranking["score"],colorscale="Blues",showscale=False,line=dict(width=1,color= "#555555"))))
    mapa.update_xaxes(title = "Crecimiento de ingresos (%)")
    mapa.update_yaxes(title="Margen EBITDA (%)")
    mapa.update_layout(height=420)
    por_sector=ranking.groupby("sector")["score"].agg(["mean" ,"count"]).sort_values("mean")
    etiquetas=[]
    for sector in por_sector.index:
        etiquetas.append(sector+" ("+str(por_sector.loc[sector,"count"])+")")
    sectores_fig=go.Figure()
    sectores_fig.add_trace(go.Bar(y=etiquetas, x=por_sector["mean"].round(1),orientation="h",marker_color="#2f5bd3"))
    sectores_fig.update_xaxes(title="Score medio")
    sectores_fig.update_layout(height=420)
    return texto,tarjetas ,html.Table(filas,style ={"width": "100%"}),aportes,mapa,sectores_fig


@app.callback(
    Output("ficha_cabecera","children"),
    Output("figura_radar","figure"),
    Output("lista_checks","children"),
    Output("kpis_pasado","children"),
    Output("figura_historico","figure"),
    Output("kpis_futuro","children"),
    Output("kpis_salud","children"),
    Output("figura_salud" , "figure"),
    Output("figura_encaje","figure"),
    Output("tabla_tesis","children"),
    Output("figura_sector", "figure"),
    Output("texto_puesto", "children"),
    Output("figura_puesto", "figure"),
    Input("url","pathname"),
    Input("tesis_actual" ,"data") ,
)
def ficha_empresa(pathname,datos):
    ticker =ticker_de_url(pathname)
    if ticker is None or datos is None:
        vacio=figura_vacia("")
        return "" ,vacio, "",[],vacio,[],[],vacio,vacio ,"",vacio,"",vacio
    df=ratios[ratios["ticker"]==ticker]
    #print(df)
    ultima=fila_de_empresa(df)
    universo=ratios[ratios["year"]==YEAR_DATOS]
    sector=df["sector"].iloc[0]
    del_sector=universo[universo["sector"]==sector]
    ranking=scoring.puntuar(ratios,datos["pesos"],datos["umbrales"],YEAR_DATOS)
    fila_ranking=ranking[ranking["ticker"]==ticker]
    puesto="-"
    score="-"
    if len(fila_ranking) > 0:
        puesto=str(fila_ranking["ranking"].iloc[0])+" de "+str(len(ranking))
        score=str(fila_ranking["score"].iloc[0])
    tickers_ranking=list(ranking["ticker"])
    enlaces=[dcc.Link("← Volver al ranking",href="/ranking")]
    if ticker in tickers_ranking:
        posicion=tickers_ranking.index(ticker)
        if posicion>0:
            enlaces.append(dcc.Link("‹ Anterior: "+tickers_ranking[posicion-1],href= "/empresa/"+tickers_ranking[posicion-1],style={"marginLeft": "25px"}))
        if posicion<len(tickers_ranking)-1:
            enlaces.append(dcc.Link("Siguiente: "+tickers_ranking[posicion+1]+" ›",href="/empresa/"+tickers_ranking[posicion+1],style={"marginLeft": "25px"}))
    cabecera=html.Div(children=[
        html.Div(children=enlaces, style = {"marginBottom": "10px"}),
        html.Div(style={"display": "flex","justifyContent": "space-between" ,"alignItems": "center"},children=[
            html.Div([html.H1(df["nombre"].iloc[0],style={"margin": "0"}), html.P(ticker+" · "+sector,style=estilo_ayuda)]),
            html.Div(style={"textAlign": "right"},children=[html.P("Score con tu tesis", style=estilo_ayuda) ,html.H1(score,style ={"margin": "0"}),html.P("Puesto "+puesto,style=estilo_ayuda)]),
        ]),
    ])
    radar=go.Figure()
    if len(fila_ranking) > 0:
        valores=[]
        nombres =[]
        for criterio in NOMBRES_CRITERIOS:
            valores.append(fila_ranking["percentil_"+criterio].iloc[0])
            nombres.append(NOMBRES_CORTOS[criterio])
        valores.append(valores[0])
        nombres.append(nombres[0])
        radar.add_trace(go.Scatterpolar(r=valores,theta= nombres,fill="toself", name =ticker))
        radar.add_trace(go.Scatterpolar(r =[50] * 7, theta = nombres, name="Mediana",line=dict(color="#999999", dash="dot")))
    radar.update_layout(polar =dict(radialaxis=dict(range=[0, 100],showticklabels=False)) , height=380,margin=dict(l=60 ,r= 60,t=30,b=30))
    prediccion= predicciones[predicciones["ticker"]== ticker]
    comprobaciones =[]
    comprobaciones.append(["Crece más que la mediana del universo",ultima["crecimiento_ingresos"]>universo["crecimiento_ingresos"].median()])
    comprobaciones.append(["Margen EBITDA por encima de la mediana de su sector",ultima["margen_ebitda"]>del_sector["margen_ebitda"].median()])
    comprobaciones.append(["Convierte en caja más de la mitad del EBITDA",ultima["conversion_caja"]>0.5])
    comprobaciones.append(["Deuda neta / EBITDA dentro de tu máximo ("+formato_veces(datos["umbrales"]["deuda_maxima"])+")",df["deuda_neta_ebitda"].fillna(0).iloc[-1] <=datos["umbrales"]["deuda_maxima"]])
    comprobaciones.append(["Capex sobre ventas menor que la mediana",ultima["capex_ventas"]<universo["capex_ventas"].median()])
    crecen = 0
    for valor in df["crecimiento_ingresos"].dropna():
        if valor>0:
            crecen=crecen+1
    comprobaciones.append(["Los ingresos han crecido en al menos el 70 % de los años", crecen >=0.7 * len(df["crecimiento_ingresos"].dropna())])
    if len(prediccion) > 0:
        comprobaciones.append(["El modelo prevé crecimiento de ingresos positivo",prediccion["pred_crecimiento_ingresos"].iloc[0]>0])
    cumplidas=0
    lista = []
    for texto,cumple in comprobaciones:
        if cumple:
            cumplidas=cumplidas+1
            lista.append(html.P("✔ "+texto,style={"color": "#15925f","margin": "6px 0"}))
        else:
            lista.append(html.P("✘ "+texto , style = {"color": "#c43a4f","margin": "6px 0"}))
    lista.insert(0,html.H3(str(cumplidas)+" de "+str(len(comprobaciones))+" comprobaciones superadas"))
    years_totales=len(df)-1
    primero=df["ingresos"].iloc[0]
    ultimo=df["ingresos"].iloc[-1]
    cagr="-"
    if primero>0 and ultimo>0 and years_totales>0:
        cagr=formato_porcentaje((ultimo/primero) ** (1/years_totales)-1)
    kpis_pasado= fila_kpis([
        kpi("Ingresos "+str(ultima["year"]),formato_millones(ultima["ingresos"]), "USD") ,
        kpi("Crecimiento anual compuesto",cagr, "desde "+str(df["year"].iloc[0])),
        kpi("Margen EBITDA", formato_porcentaje(ultima["margen_ebitda"]),"mediana del sector: "+formato_porcentaje(del_sector["margen_ebitda"].median())),
        kpi("Último crecimiento",formato_porcentaje(ultima["crecimiento_ingresos"]), "mediana del universo: "+formato_porcentaje(universo["crecimiento_ingresos"].median())),
    ])
    fig=make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=df["year"], y = df["ingresos"]/1000000 , name= "Ingresos (M USD)"),secondary_y=False)
    fig.add_trace(go.Scatter(x = df["year"],y = df["margen_ebitda"] * 100,name="Margen EBITDA (%)",mode = "lines+markers"),secondary_y = True)
    kpis_futuro=html.P("No hay predicción para esta empresa.")
    if len(prediccion) > 0:
        year_pred=prediccion["year_prediccion"].iloc[0]
        margen_pred=prediccion["pred_margen_ebitda"].iloc[0]
        crecimiento_pred=prediccion["pred_crecimiento_ingresos"].iloc[0]
        ingresos_pred=df["ingresos"].iloc[-1] * (1+crecimiento_pred)
        fig.add_trace(go.Bar(x =[year_pred], y=[ingresos_pred/1000000], name ="Ingresos previstos") ,secondary_y=False)
        fig.add_trace(go.Scatter(x = [df["year"].iloc[-1],year_pred], y= [df["margen_ebitda"].iloc[-1] * 100,margen_pred * 100],name="Margen previsto",mode="lines+markers", line=dict(dash="dash")),secondary_y=True)
        kpis_futuro= html.Div([
            fila_kpis([
                kpi("Crecimiento previsto "+str(year_pred),formato_porcentaje(crecimiento_pred), prediccion["modelo_crecimiento_ingresos"].iloc[0]),
                kpi("Margen previsto "+str(year_pred),formato_porcentaje(margen_pred),prediccion["modelo_margen_ebitda"].iloc[0]),
                kpi("Ingresos previstos "+str(year_pred), formato_millones(ingresos_pred), "USD"),
            ]) ,
            html.P(["¿Te fías de la previsión? ",dcc.Link("Mira cómo han acertado los modelos",href="/modelos")],style =estilo_ayuda),
        ])
    fig.update_layout(height=380 ,legend=dict(orientation="h"))
    kpis_salud=fila_kpis([
        kpi("Deuda neta / EBITDA", formato_veces(ultima["deuda_neta_ebitda"]), "tu máximo: "+formato_veces(datos["umbrales"]["deuda_maxima"])) ,
        kpi("Conversión de caja", formato_porcentaje(ultima["conversion_caja"]), "caja libre sobre EBITDA"),
        kpi("Capex / ventas", formato_porcentaje(ultima["capex_ventas"]),"mediana: "+formato_porcentaje(universo["capex_ventas"].median())),
    ])
    salud=make_subplots(rows=1,cols= 2 ,subplot_titles= ["Deuda neta / EBITDA","Conversión de caja (%)"])
    salud.add_trace(go.Bar(x=df["year"],y=df["deuda_neta_ebitda"], showlegend=False),row=1,col=1)
    salud.add_trace(go.Bar(x = df["year"],y=df["conversion_caja"] * 100,showlegend=False),row=1,col=2)
    salud.update_layout(height=320)
    encaje=go.Figure()
    if len(fila_ranking) > 0:
        nombres =[]
        valores=[]
        textos=[]
        for criterio in NOMBRES_CRITERIOS:
            nombres.append(NOMBRES_CRITERIOS[criterio])
            valores.append(fila_ranking["percentil_"+criterio].iloc[0])
            textos.append("peso "+str(round(datos["pesos"][criterio] * 100))+" %")
        encaje.add_trace(go.Bar(y = nombres,x=valores, orientation="h",text = textos, textposition="auto"))
        encaje.update_xaxes(range =[0 ,100], title ="Percentil frente al universo")
    encaje.update_layout(height=320)
    filas= [html.Thead(html.Tr([html.Th("Tesis"), html.Th("Puesto"), html.Th("Score")]))]
    cuerpo=[]
    tesis_comparadas= [["Value",scoring.TESIS["Value"]] , ["Growth",scoring.TESIS["Growth"]],["Tu tesis" , datos["respuestas"]]]
    for nombre,respuestas in tesis_comparadas:
        ranking_tesis =scoring.ranking_respuestas(ratios,respuestas,YEAR_DATOS)
        fila_tesis= ranking_tesis[ranking_tesis["ticker"] ==ticker]
        if len(fila_tesis)>0:
            cuerpo.append(html.Tr([html.Td(nombre), html.Td(str(fila_tesis["ranking"].iloc[0])+" de "+str(len(ranking_tesis))),html.Td(str(fila_tesis["score"].iloc[0]))]))
    filas.append(html.Tbody(cuerpo))
    comparacion = go.Figure()
    criterios_sector = ["crecimiento_ingresos","margen_ebitda","conversion_caja","capex_ventas"]
    nombres_sector = []
    valores_empresa=[]
    valores_sector=[]
    valores_universo =[]
    for criterio in criterios_sector:
        nombres_sector.append(NOMBRES_CRITERIOS[criterio])
        valores_empresa.append(ultima[criterio] * 100)
        valores_sector.append(del_sector[criterio].median() * 100)
        valores_universo.append(universo[criterio].median() * 100)
    comparacion.add_trace(go.Bar(x=nombres_sector,y=valores_empresa,name=ticker,marker_color="#2f5bd3"))
    comparacion.add_trace(go.Bar(x= nombres_sector,y=valores_sector,name="Mediana de su sector", marker_color="#38bdf8"))
    comparacion.add_trace(go.Bar(x=nombres_sector,y=valores_universo, name="Mediana del universo",marker_color="#aaaaaa"))
    comparacion.update_yaxes(title="%")
    comparacion.update_layout(barmode="group", height=360,legend=dict(orientation="h"))
    years_puesto=[]
    puestos=[]
    for year in df[df["year"]<=YEAR_DATOS]["year"]:
        ranking_year =scoring.puntuar(ratios,datos["pesos"],datos["umbrales"],year)
        fila_year=ranking_year[ranking_year["ticker"]== ticker]
        if len(fila_year)>0:
            years_puesto.append(year)
            puestos.append(fila_year["ranking"].iloc[0])
    evolucion=go.Figure()
    texto_puesto=""
    if len(puestos)>1:
        evolucion.add_trace(go.Scatter(x = years_puesto,y=puestos,mode="lines+markers",line=dict(color="#2f5bd3")))
        evolucion.update_yaxes(autorange ="reversed", title="Puesto")
        evolucion.update_xaxes(title="Año")
        if puestos[-1]<puestos[0]:
            texto_puesto="Ha subido del puesto "+str(puestos[0])+" en "+str(years_puesto[0])+" al "+str(puestos[-1])+" en "+str(years_puesto[-1])+"."
        elif puestos[-1]>puestos[0]:
            texto_puesto = "Ha bajado del puesto "+str(puestos[0])+" en "+str(years_puesto[0])+" al "+str(puestos[-1])+" en "+str(years_puesto[-1])+"."
        else:
            texto_puesto= "Se mantiene en el puesto "+str(puestos[0])+" entre "+str(years_puesto[0])+" y "+str(years_puesto[-1])+"."
    evolucion.update_layout(height=320)
    return cabecera, radar ,lista,kpis_pasado , fig,kpis_futuro,kpis_salud,salud,encaje,html.Table(filas,style ={"width": "100%"}),comparacion,texto_puesto, evolucion


@app.callback(
    Output("sim_crecimiento", "value"),
    Output("sim_margen","value"),
    Output("sim_conversion", "value") ,
    Input("url", "pathname"),
)
def iniciar_simulador(pathname):
    ticker=ticker_de_url(pathname)
    if ticker is None:
        return 10, 20,60
    df=ratios[ratios["ticker"]==ticker]
    ultima =fila_de_empresa(df)
    prediccion= predicciones[predicciones["ticker"]== ticker]
    crecimiento=ultima["crecimiento_ingresos"]
    margen=ultima["margen_ebitda"]
    if len(prediccion) > 0:
        crecimiento=prediccion["pred_crecimiento_ingresos"].iloc[0]
        margen=prediccion["pred_margen_ebitda"].iloc[0]
    conversion=ultima["conversion_caja"]
    if pd.isna(crecimiento):
        crecimiento=0.05
    if pd.isna(margen):
        margen=0.2
    if pd.isna(conversion):
        conversion=0.6
    crecimiento=min(max(round(crecimiento * 100) ,-10), 40)
    margen=min(max(round(margen * 100),0),80)
    conversion=min(max(round(conversion * 20) * 5,0) , 100)
    return crecimiento,margen, conversion


@app.callback(
    Output("kpis_simulador","children"),
    Output("figura_simulador", "figure"),
    Output("texto_simulador", "children"),
    Input("sim_crecimiento" , "value"),
    Input("sim_margen" , "value"),
    Input("sim_conversion","value"),
    Input("sim_entrada" , "value"),
    Input("sim_apalancamiento", "value"),
    Input("sim_salida","value"),
    Input("sim_years","value"),
    Input("url","pathname"),
)
def simular(crecimiento,margen ,conversion, entrada ,apalancamiento, salida ,years,pathname):
    ticker=ticker_de_url(pathname)
    if ticker is None:
        return [],figura_vacia(""),""
    df=ratios[ratios["ticker"]==ticker]
    ultima= fila_de_empresa(df)
    if pd.isna(ultima["ebitda"]) or ultima["ebitda"]<=0:
        return [], figura_vacia("Esta empresa tiene EBITDA no positivo y no se puede simular"),""
    if apalancamiento>=entrada:
        return [],figura_vacia("La deuda no puede ser mayor que el precio de compra"),""
    equity,equity_salida, ebitdas, deudas=simular_operacion(ultima["ebitda"] ,ultima["ingresos"],crecimiento/100,margen/100,conversion/100,entrada,apalancamiento, salida , years)
    if equity_salida<=0:
        multiplo =0
        tir=-1
    else:
        multiplo=equity_salida/equity
        tir=multiplo ** (1/years)-1
    kpis = fila_kpis([
        kpi("TIR del capital" , formato_porcentaje(tir),"rentabilidad anual"),
        kpi("Múltiplo del capital",str(round(multiplo ,1))+"x","dinero recuperado por cada euro"),
        kpi("Capital invertido", formato_millones(equity),"USD"),
        kpi("Deuda neta / EBITDA a la salida",formato_veces(deudas[-1]/ebitdas[-1]),"al cabo de "+str(years)+" años"),
    ])
    fig=make_subplots(specs=[[{"secondary_y": True}]])
    years_x= []
    ebitdas_millones=[]
    deudas_millones=[]
    for i in range(len(ebitdas)):
        years_x.append(i)
        ebitdas_millones.append(ebitdas[i]/1000000)
        deudas_millones.append(deudas[i]/1000000)
    fig.add_trace(go.Bar(x=years_x,y=ebitdas_millones, name="EBITDA (M USD)"),secondary_y=False)
    fig.add_trace(go.Scatter(x= years_x,y=deudas_millones,name="Deuda neta (M USD)",mode= "lines+markers"),secondary_y=True)
    fig.update_xaxes(title="Año de la inversión")
    fig.update_layout(height=340, legend=dict(orientation ="h"))
    texto="Compras a "+str(entrada)+"x EBITDA con "+str(apalancamiento)+"x de deuda y vendes a "+str(salida)+"x pasados "+str(years)+" años."
    return kpis,fig,texto


@app.callback(
    Output("tabla_metricas","children"),
    Input("url","pathname"),
)
def tabla_metricas(pathname):
    filas = [html.Thead(html.Tr([html.Th("Objetivo"),html.Th("Modelo"),html.Th("MAE"),html.Th("RMSE"),html.Th("R²")]))]
    cuerpo=[]
    for i in range(len(metricas)):
        fila=metricas.iloc[i]
        cuerpo.append(html.Tr([
            html.Td(NOMBRES_CRITERIOS[fila["objetivo"]]),
            html.Td(fila["modelo"]),
            html.Td(str(round(fila["MAE"],4))),
            html.Td(str(round(fila["RMSE"],4))),
            html.Td(str(round(fila["R2"], 3))) ,
        ]))
    filas.append(html.Tbody(cuerpo))
    return html.Table(filas, style ={"width": "100%"})


@app.callback(
    Output("texto_backtest","children"),
    Output("kpis_backtest","children"),
    Output("figura_backtest","figure"),
    Input("tesis_actual" ,"data") ,
)
def hacer_backtest(datos):
    if datos is None:
        return "",[], figura_vacia("")
    resultado=scoring.backtest(ratios,datos["pesos"], datos["umbrales"])
    resultado= resultado.dropna()
    #print(resultado)
    if len(resultado)==0:
        return "", [],figura_vacia("No hay años suficientes para el backtest")
    gana = 0
    for i in range(len(resultado)):
        if resultado["crecimiento_top"].iloc[i] > resultado["crecimiento_universo"].iloc[i]:
            gana=gana+1
    diferencia_crecimiento=(resultado["crecimiento_top"]-resultado["crecimiento_universo"]).mean()
    diferencia_margen=(resultado["margen_top"]-resultado["margen_universo"]).mean()
    if gana*2>len(resultado):
        veredicto="Sí, en general."
    else:
        veredicto="No, en general."
    texto=html.P(veredicto+" Con tu tesis, el top 10 creció más que la mediana en "+str(gana)+" de "+str(len(resultado))+" años y su margen EBITDA fue de media "+formato_puntos(diferencia_margen)+" mayor.")
    tarjetas=fila_kpis([
        kpi("Años en que tu top 10 creció más", str(gana)+" / "+str(len(resultado)),"que la mediana del universo"),
        kpi("Crecimiento extra medio",formato_puntos(diferencia_crecimiento),"sobre la mediana"),
        kpi("Margen extra medio",formato_puntos(diferencia_margen),"sobre la mediana"),
    ])
    fig=make_subplots(rows=1,cols=2,subplot_titles= ["Crecimiento al año siguiente (%)","Margen EBITDA al año siguiente (%)"])
    fig.add_trace(go.Bar(x=resultado["year"],y=resultado["crecimiento_top"] * 100,name="Top 10 de tu tesis", marker_color="#1f77b4"),row =1 ,col =1)
    fig.add_trace(go.Bar(x = resultado["year"],y= resultado["crecimiento_universo"] * 100,name="Mediana de todas", marker_color="#aaaaaa"),row=1,col = 1)
    fig.add_trace(go.Bar(x=resultado["year"],y=resultado["margen_top"] * 100,name="Top 10 de tu tesis",marker_color ="#1f77b4",showlegend=False),row=1 ,col=2)
    fig.add_trace(go.Bar(x=resultado["year"],y=resultado["margen_universo"] * 100,name="Mediana de todas",marker_color="#aaaaaa",showlegend =False),row=1,col= 2)
    fig.update_layout(barmode= "group", height=420)
    return texto, tarjetas,fig


@app.callback(
    Output("texto_comparar" , "children"),
    Output("figura_comparar", "figure"),
    Input("dropdown_tesis_1","value"),
    Input("dropdown_tesis_2","value"),
    Input("tesis_actual" ,"data") ,
)
def comparar_tesis(tesis_1,tesis_2, datos):
    if datos is None:
        return "",figura_vacia("")
    if tesis_1=="Mi tesis":
        respuestas_1= datos["respuestas"]
    else:
        respuestas_1 = scoring.TESIS[tesis_1]
    if tesis_2=="Mi tesis":
        respuestas_2=datos["respuestas"]
    else:
        respuestas_2=scoring.TESIS[tesis_2]
    ranking_1= scoring.ranking_respuestas(ratios,respuestas_1)
    ranking_2=scoring.ranking_respuestas(ratios,respuestas_2)
    juntos=ranking_1[["ticker", "ranking"]].merge(ranking_2[["ticker","ranking"]], on="ticker",suffixes=("_1","_2"))
    juntos["salto"]= juntos["ranking_1"]-juntos["ranking_2"]
    en_comun= 0
    top_2=list(ranking_2["ticker"].head(10))
    for ticker in ranking_1["ticker"].head(10):
        if ticker in top_2:
            en_comun=en_comun+1
    mayor_subida=juntos.sort_values("salto",ascending=False).iloc[0]
    mayor_bajada=juntos.sort_values("salto").iloc[0]
    texto=[
        html.P("Empresas en común en el top 10: "+str(en_comun)+" de 10"),
        html.P("La que más sube con "+tesis_2+": "+mayor_subida["ticker"]+" (del "+str(mayor_subida["ranking_1"])+" al "+str(mayor_subida["ranking_2"])+")"),
        html.P("La que más baja con "+tesis_2+": "+mayor_bajada["ticker"]+" (del "+str(mayor_bajada["ranking_1"])+" al "+str(mayor_bajada["ranking_2"])+")"),
    ]
    fig=go.Figure()
    fig.add_trace(go.Scatter(x = juntos["ranking_1"], y=juntos["ranking_2"],text=juntos["ticker"],mode="markers+text",textposition= "top center"))
    fig.update_xaxes(title="Puesto con "+tesis_1, autorange="reversed")
    fig.update_yaxes(title = "Puesto con "+tesis_2,autorange="reversed")
    fig.update_layout(height=550)
    return texto,fig


@app.callback(
    Output("resultado_csv","children"),
    Input("subir_csv" ,"contents"),
    Input("tesis_actual" ,"data") ,
    State("subir_csv","filename"),
)
def subir_csv(contenido,datos,nombre_archivo):
    if contenido is None or datos is None:
        return ""
    tipo,texto_base64=contenido.split(",")
    try:
        texto_csv=base64.b64decode(texto_base64).decode("utf-8")
        df= pd.read_csv(io.StringIO(texto_csv))
    except Exception:
        return html.P("No se ha podido leer "+str(nombre_archivo)+", tiene que ser un CSV.")
    for columna in ["ticker","year","ingresos"]:
        if columna not in df.columns:
            return html.P("Falta la columna "+columna+". Mira la plantilla.")
    ratios_csv= calcular_ratios(df)
    ranking=scoring.puntuar_csv(ratios,ratios_csv, datos["pesos"],datos["umbrales"])
    privadas=ranking[ranking["origen"]== "CSV"]
    textos=[]
    for i in range(len(privadas)):
        fila=privadas.iloc[i]
        textos.append(html.H4(fila["nombre"]+": "+str(fila["score"])+" puntos, puesto "+str(fila["ranking"])+" de "+str(len(ranking))))
    filas=[html.Thead(html.Tr([html.Th("#"),html.Th("Ticker"),html.Th("Empresa"),html.Th("Sector"),html.Th("Score"), html.Th("Crecimiento"),html.Th("Margen EBITDA")]))]
    cuerpo=[]
    for i in range(len(ranking)):
        fila=ranking.iloc[i]
        if fila["origen"]=="CSV":
            estilo_fila={"backgroundColor": "#fff3c4","fontWeight": "bold"}
        else:
            estilo_fila={}
        cuerpo.append(html.Tr(style=estilo_fila,children =[
            html.Td(str(fila["ranking"])),
            html.Td(fila["ticker"]),
            html.Td(fila["nombre"]),
            html.Td(fila["sector"]),
            html.Td(str(fila["score"])) ,
            html.Td(formato_porcentaje(fila["crecimiento_ingresos"])) ,
            html.Td(formato_porcentaje(fila["margen_ebitda"])),
        ]))
    filas.append(html.Tbody(cuerpo))
    return html.Div(textos+[html.Table(filas,style={"width": "100%"})])


if __name__=="__main__":
    app.run(debug = True)
