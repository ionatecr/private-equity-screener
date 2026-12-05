import base64
import io

import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, State, ctx, dcc, html
from plotly.subplots import make_subplots

from src.scoring import scoring
from src.api.api import crear_api
from src.app.datos import COLORES , NOMBRES_CORTOS,NOMBRES_CRITERIOS,YEAR_DATOS, metricas, ratios
from src.app.componentes import enlace_nav,tabla_html,estilo_ayuda,estilo_pagina ,figura_vacia,fila_kpis,formato_millones,formato_porcentaje,formato_puntos,formato_veces,kpi,logo
from src.app.funciones import agrupar_empresas,buscar_atipicas,describir_grupo,fila_de_empresa, lista_alertas ,resumen_backtest, simular_operacion,ticker_de_url,vista_de_url
from src.app.tema import estilo_raiz
from src.app.vistas import vista_comparar, vista_csv,vista_empresa, vista_grupos,vista_modelos,vista_ranking, vista_test
from src.features.ratios import calcular_ratios

app=Dash(__name__)
app.title="Private Equity Screener"
server=app.server

crear_api(server)


def pedir_api(ruta,parametros=None):
    respuesta=server.test_client().get(ruta,query_string=parametros)
    return respuesta


def ranking_api(respuestas,pesos =None,sectores= None,excluir=False):
    parametros={"top": 100}
    for clave in respuestas:
        parametros[clave]=respuestas[clave]
    if pesos is not None:
        for criterio in pesos:
            parametros["peso_"+criterio]=pesos[criterio]
    if sectores is not None and len(sectores)>0:
        parametros["sectores"]=",".join(sectores)
    if excluir:
        parametros["excluir"]=1
    datos=pedir_api("/api/ranking",parametros).get_json()
    return pd.DataFrame(datos["ranking"])


def prediccion_api(ticker):
    respuesta=pedir_api("/api/prediccion/"+ticker)
    if respuesta.status_code!=200:
        return pd.DataFrame()
    return pd.DataFrame([respuesta.get_json()])

app.layout=html.Div(
    style=estilo_raiz,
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
                enlace_nav("grupos" , "/grupos","◎","Grupos de empresas"),
                enlace_nav("csv","/csv","⇪","Tus empresas"),
            ],
        ),
        html.Div(
            style = estilo_pagina,
            children =[vista_test,vista_ranking,vista_empresa,vista_modelos ,vista_comparar, vista_grupos, vista_csv],
        ),
    ],
)


VISTAS=["test","ranking","empresa","modelos","comparar","grupos","csv"]
ENLACES = ["test","ranking", "modelos", "comparar","grupos","csv"]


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
    [Output("peso_"+criterio,"value") for criterio in NOMBRES_CRITERIOS],
    Input("slider_crecimiento","value"),
    Input("slider_caja","value"),
    Input("slider_deuda","value"),
    Input("slider_capex","value") ,
    Input("slider_tamano","value"),
    Input("slider_horizonte", "value"),
)
def ajustar_sliders_peso(crecimiento , caja, deuda,capex,tamano,horizonte):
    respuestas={"crecimiento": crecimiento, "caja": caja,"deuda": deuda , "capex": capex,"tamano": tamano,"horizonte": horizonte}
    importancias= scoring.test_a_importancias(respuestas)
    valores=[]
    for criterio in NOMBRES_CRITERIOS:
        valores.append(min(importancias[criterio],10))
    return valores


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
    [Input("peso_"+criterio,"value") for criterio in NOMBRES_CRITERIOS],
)
def guardar_tesis(crecimiento,caja,deuda,capex, tamano,horizonte,sectores_elegidos,excluir ,*valores_peso):
    respuestas={"crecimiento": crecimiento, "caja": caja,"deuda": deuda , "capex": capex,"tamano": tamano,"horizonte": horizonte}
    importancias={}
    criterios=list(NOMBRES_CRITERIOS)
    for i in range(len(criterios)):
        importancias[criterios[i]]=valores_peso[i]
    pesos=scoring.normalizar(importancias)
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
    Output("figura_radar_ranking","figure"),
    Input("tesis_actual" ,"data") ,
    Input("filtro_top","value"),
)
def actualizar_ranking(datos , top):
    if datos is None:
        vacio=figura_vacia("")
        return "" , [],"" , vacio, vacio,vacio,vacio
    ranking= ranking_api(datos["respuestas"], datos["pesos"],datos["sectores"], datos["excluir"])
    if len(ranking)==0:
        vacio=figura_vacia("")
        return "Ninguna empresa cumple los filtros.",[],"",vacio,vacio,vacio,vacio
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
            html.Td(html.Div(style={"display": "flex","alignItems": "center"},children=[logo(fila["ticker"]),html.Div([dcc.Link(fila["ticker"], href= "/empresa/"+fila["ticker"] , style={"fontWeight": "bold"}),html.Div(fila["nombre"], style =estilo_ayuda)])])),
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
    aportes.update_layout(barmode="stack",height=440,legend= dict(orientation="h",yanchor="bottom",y=1.02),margin=dict(t=110))
    aportes.update_yaxes(autorange="reversed")
    aportes.update_xaxes(title ="Puntos de score")
    mapa=go.Figure()
    mapa.add_trace(go.Scatter(x=ranking["crecimiento_ingresos"] * 100,y= ranking["margen_ebitda"] * 100 ,text=ranking["ticker"],mode="markers",marker=dict(size=ranking["score"]/4+4, color=ranking["score"],colorscale=[[0,"#e3e4fa"],[1,"#2a2fa8"]],showscale=False,line=dict(width=1,color= "white"))))
    mapa.update_xaxes(title = "Crecimiento de ingresos (%)")
    mapa.update_yaxes(title="Margen EBITDA (%)")
    mapa.update_layout(height=420)
    por_sector=ranking.groupby("sector")["score"].agg(["mean" ,"count"]).sort_values("mean")
    etiquetas=[]
    for sector in por_sector.index:
        etiquetas.append(sector+" ("+str(por_sector.loc[sector,"count"])+")")
    sectores_fig=go.Figure()
    sectores_fig.add_trace(go.Bar(y=etiquetas, x=por_sector["mean"].round(1),orientation="h",marker_color="#494fdf"))
    sectores_fig.update_xaxes(title="Score medio")
    sectores_fig.update_layout(height=420)
    radar_ranking=go.Figure()
    nombres_radar=[]
    for criterio in NOMBRES_CRITERIOS:
        nombres_radar.append(NOMBRES_CORTOS[criterio])
    nombres_radar.append(nombres_radar[0])
    for i in range(len(primeras.head(5))):
        fila=primeras.iloc[i]
        valores_radar=[]
        for criterio in NOMBRES_CRITERIOS:
            valores_radar.append(fila["percentil_"+criterio])
        valores_radar.append(valores_radar[0])
        radar_ranking.add_trace(go.Scatterpolar(r=valores_radar ,theta=nombres_radar,name= fila["ticker"]))
    radar_ranking.update_layout(polar=dict(radialaxis=dict(range=[0,100],showticklabels=False)),height=440,margin=dict(l = 60, r=60,t=30,b=30))
    return texto,tarjetas, html.Table(filas, style ={"width": "100%"}),aportes,mapa, sectores_fig,radar_ranking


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
    Output("tabla_financiera","children") ,
    Output("tabla_criterios","children") ,
    Output("tabla_pares","children"),
    Input("url","pathname"),
    Input("tesis_actual" ,"data") ,
)
def ficha_empresa(pathname,datos):
    ticker =ticker_de_url(pathname)
    if ticker is None or datos is None:
        vacio=figura_vacia("")
        return "",vacio,"",[] ,vacio,[],[], vacio,vacio,"",vacio,"",vacio,"","",""
    df=ratios[ratios["ticker"]==ticker]
    #print(df)
    ultima=fila_de_empresa(df)
    universo=ratios[ratios["year"]==YEAR_DATOS]
    sector=df["sector"].iloc[0]
    del_sector=universo[universo["sector"]==sector]
    ranking=ranking_api(datos["respuestas"],datos["pesos"])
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
    indice=[]
    for nombre,destino in [["Resumen","#resumen"],["Finanzas","#finanzas"],["Previsión","#prevision"] , ["Posición","#posicion"],["Simulador","#simulador"]]:
        indice.append(html.A(nombre,href=destino,style={"marginRight": "20px"}))
    kpis_cabecera =fila_kpis([
        kpi("EBITDA "+str(ultima["year"]),formato_millones(ultima["ebitda"]),"USD"),
        kpi("Flujo de caja libre",formato_millones(ultima["flujo_caja_libre"]),"USD"),
        kpi("Caja",formato_millones(ultima["caja"]),"USD"),
        kpi("Deuda neta",formato_millones(ultima["deuda_neta"]),"USD"),
    ])
    cabecera=html.Div(children=[
        html.Div(children=enlaces, style = {"marginBottom": "10px"}),
        html.Div(style={"display": "flex","justifyContent": "space-between" ,"alignItems": "center"},children=[
            html.Div(style={"display": "flex","alignItems": "center"},children=[logo(ticker,56),html.Div([html.H1(df["nombre"].iloc[0],style={"margin": "0"}), html.P(ticker+" · "+sector,style=estilo_ayuda)])]),
            html.Div(style={"textAlign": "right"},children=[html.P("Score con tu tesis", style=estilo_ayuda) ,html.H1(score,style ={"margin": "0"}),html.P("Puesto "+puesto,style=estilo_ayuda)]),
        ]),
        kpis_cabecera,
        html.P(indice, style={"margin": "15px 0 0 0"}) ,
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
        radar.add_trace(go.Scatterpolar(r =[50] * 7, theta = nombres, name="Mediana",line=dict(color="#b5bcc2", dash="dot")))
    radar.update_layout(polar =dict(radialaxis=dict(range=[0, 100],showticklabels=False)) , height=380,margin=dict(l=60 ,r= 60,t=30,b=30))
    prediccion=prediccion_api(ticker)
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
            lista.append(html.P("✔ "+texto,style={"color": "#00a87e","margin": "6px 0"}))
        else:
            lista.append(html.P("✘ "+texto , style = {"color": "#e23b4a","margin": "6px 0"}))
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
    comparacion.add_trace(go.Bar(x=nombres_sector,y=valores_empresa,name=ticker,marker_color="#494fdf"))
    comparacion.add_trace(go.Bar(x= nombres_sector,y=valores_sector,name="Mediana de su sector", marker_color="#a5a8ef"))
    comparacion.add_trace(go.Bar(x=nombres_sector,y=valores_universo, name="Mediana del universo",marker_color="#dcdcdc"))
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
        evolucion.add_trace(go.Scatter(x = years_puesto,y=puestos,mode="lines+markers",line=dict(color="#494fdf")))
        evolucion.update_yaxes(autorange ="reversed", title="Puesto")
        evolucion.update_xaxes(title="Año")
        if puestos[-1]<puestos[0]:
            texto_puesto="Ha subido del puesto "+str(puestos[0])+" en "+str(years_puesto[0])+" al "+str(puestos[-1])+" en "+str(years_puesto[-1])+"."
        elif puestos[-1]>puestos[0]:
            texto_puesto = "Ha bajado del puesto "+str(puestos[0])+" en "+str(years_puesto[0])+" al "+str(puestos[-1])+" en "+str(years_puesto[-1])+"."
        else:
            texto_puesto= "Se mantiene en el puesto "+str(puestos[0])+" entre "+str(years_puesto[0])+" y "+str(years_puesto[-1])+"."
    evolucion.update_layout(height=320)
    ultimos=df[df["year"]<=YEAR_DATOS].tail(6)
    titulos_fin= [""]
    for year in ultimos["year"]:
        titulos_fin.append(str(year))
    indicadores= [["Ingresos", "ingresos","dinero"],["Crecimiento","crecimiento_ingresos","porcentaje"],["EBITDA","ebitda","dinero"], ["Margen EBITDA", "margen_ebitda", "porcentaje"],["Flujo de caja libre", "flujo_caja_libre", "dinero"], ["Conversión de caja", "conversion_caja","porcentaje"], ["Deuda neta", "deuda_neta","dinero"], ["Deuda neta / EBITDA", "deuda_neta_ebitda", "veces"], ["Capex / ventas", "capex_ventas","porcentaje"]]
    filas_fin=[]
    for nombre,columna , tipo in indicadores:
        fila_fin=[nombre]
        for valor in ultimos[columna]:
            if tipo== "dinero":
                fila_fin.append(formato_millones(valor))
            elif tipo=="porcentaje":
                fila_fin.append(formato_porcentaje(valor))
            else:
                fila_fin.append(formato_veces(valor))
        filas_fin.append(fila_fin)
    filas_criterios= []
    for criterio in NOMBRES_CRITERIOS:
        serie=universo[criterio]
        valor =ultima[criterio]
        if criterio=="ingresos":
            valor_texto=formato_millones(valor)
            mediana_sector=formato_millones(del_sector[criterio].median())
            mediana_universo=formato_millones(serie.median())
        elif criterio== "deuda_neta_ebitda":
            valor_texto =formato_veces(valor)
            mediana_sector = formato_veces(del_sector[criterio].median())
            mediana_universo=formato_veces(serie.median())
        else:
            valor_texto=formato_porcentaje(valor)
            mediana_sector = formato_porcentaje(del_sector[criterio].median())
            mediana_universo=formato_porcentaje(serie.median())
        puesto_criterio="-"
        if not pd.isna(valor):
            if scoring.CRITERIOS[criterio]=="menor":
                mejores_que=(serie<valor).sum()
            else:
                mejores_que=(serie>valor).sum()
            puesto_criterio=str(mejores_que+1)+" de "+str(serie.notna().sum())
        filas_criterios.append([NOMBRES_CRITERIOS[criterio], valor_texto,mediana_sector,mediana_universo,puesto_criterio])
    pares = ranking[ranking["sector"]==sector]
    filas_pares=[]
    for i in range(len(pares)):
        par=pares.iloc[i]
        if par["ticker"] ==ticker:
            enlace_par=html.B(par["ticker"]+" (esta empresa)")
        else:
            enlace_par =html.Span([logo(par["ticker"],20),dcc.Link(par["ticker"], href="/empresa/"+par["ticker"])])
        filas_pares.append([str(par["ranking"]),enlace_par,str(par["score"]),formato_porcentaje(par["crecimiento_ingresos"]),formato_porcentaje(par["margen_ebitda"]),formato_veces(par["deuda_neta_ebitda"])])
    tabla_financiera=tabla_html(titulos_fin, filas_fin)
    tabla_criterios=tabla_html(["Criterio","Valor" , "Mediana del sector", "Mediana del universo","Puesto"],filas_criterios)
    tabla_pares=tabla_html(["#","Empresa" , "Score","Crecimiento", "Margen EBITDA", "Deuda neta / EBITDA"],filas_pares)
    return cabecera, radar,lista,kpis_pasado,fig,kpis_futuro, kpis_salud,salud,encaje , html.Table(filas,style ={"width": "100%"}),comparacion,texto_puesto, evolucion, tabla_financiera,tabla_criterios ,tabla_pares


@app.callback(
    Output("lista_alertas","children"),
    Input("url","pathname"),
)
def alertas_ficha(pathname):
    ticker =ticker_de_url(pathname)
    if ticker is None:
        return ""
    df=ratios[ratios["ticker"]==ticker]
    alertas=lista_alertas(df)
    atipicas=buscar_atipicas(8)
    if ticker in list(atipicas["ticker"]):
        alertas.append("Isolation Forest la considera una de las 8 empresas más atípicas del universo")
    if len(alertas)==0:
        return html.P("✔ Sin alertas con los datos de "+str(YEAR_DATOS),style={"color": "#00a87e","margin": "6px 0"})
    lista = []
    for alerta in alertas:
        lista.append(html.P("⚠ "+alerta,style={"color": "#ec7e00","margin": "6px 0"}))
    return lista


@app.callback(
    Output("sim_crecimiento", "value"),
    Output("sim_margen","value"),
    Output("sim_conversion", "value") ,
    Input("url","pathname"),
)
def iniciar_simulador(pathname):
    ticker =ticker_de_url(pathname)
    if ticker is None:
        return 10, 20,60
    df=ratios[ratios["ticker"]==ticker]
    ultima=fila_de_empresa(df)
    prediccion=prediccion_api(ticker)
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
    ticker =ticker_de_url(pathname)
    if ticker is None:
        return [],figura_vacia(""),""
    df=ratios[ratios["ticker"]==ticker]
    ultima=fila_de_empresa(df)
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
    fig.add_trace(go.Bar(x=resultado["year"],y=resultado["crecimiento_top"] * 100,name="Top 10 de tu tesis", marker_color="#494fdf"),row =1 ,col =1)
    fig.add_trace(go.Bar(x = resultado["year"],y= resultado["crecimiento_universo"] * 100,name="Mediana de todas", marker_color="#dcdcdc"),row=1,col = 1)
    fig.add_trace(go.Bar(x=resultado["year"],y=resultado["margen_top"] * 100,name="Top 10 de tu tesis",marker_color ="#494fdf",showlegend=False),row=1 ,col=2)
    fig.add_trace(go.Bar(x=resultado["year"],y=resultado["margen_universo"] * 100,name="Mediana de todas",marker_color="#dcdcdc",showlegend =False),row=1,col= 2)
    fig.update_layout(barmode= "group", height=420)
    return texto, tarjetas,fig


@app.callback(
    Output("texto_tesis_vs", "children"),
    Output("figura_tesis_vs","figure"),
    Output("tabla_tesis_vs","children"),
    Output("texto_top_vs","children"),
    Output("tabla_top_vs", "children"),
    Output("tabla_elegidas","children"),
    Input("tesis_actual" ,"data") ,
)
def backtest_extra(datos):
    if datos is None:
        return "",figura_vacia("") ,"","", "", ""
    tesis_comparadas=[["Mi tesis",datos["pesos"],datos["umbrales"]]]
    for nombre in ["Value","Growth"]:
        tesis_comparadas.append([nombre,scoring.test_a_pesos(scoring.TESIS[nombre]), scoring.test_a_umbrales(scoring.TESIS[nombre])])
    nombres=[]
    crecimientos=[]
    margenes=[]
    filas_tesis=[]
    for nombre, pesos,umbrales in tesis_comparadas:
        resultado=scoring.backtest(ratios,pesos,umbrales).dropna()
        if len(resultado)==0:
            continue
        gana,total, dif_crecimiento, dif_margen=resumen_backtest(resultado)
        nombres.append(nombre)
        crecimientos.append(dif_crecimiento * 100)
        margenes.append(dif_margen * 100)
        filas_tesis.append([nombre,str(gana)+" de "+str(total),formato_puntos(dif_crecimiento),formato_puntos(dif_margen)])
    if len(nombres)==0:
        return "",figura_vacia("No hay años suficientes para el backtest"), "","","" ,""
    mejor=0
    for i in range(len(nombres)):
        if crecimientos[i]>crecimientos[mejor]:
            mejor=i
    texto_tesis="La tesis con mayor crecimiento extra medio sobre la mediana fue "+nombres[mejor]+", con "+str(round(crecimientos[mejor], 1))+" puntos."
    fig=go.Figure()
    fig.add_trace(go.Bar(x = nombres, y= crecimientos,name= "Crecimiento extra (puntos)",marker_color="#494fdf"))
    fig.add_trace(go.Bar(x=nombres,y=margenes, name = "Margen extra (puntos)", marker_color="#00a87e"))
    fig.update_layout(barmode="group",height=320, legend=dict(orientation="h"))
    tabla_tesis=tabla_html(["Tesis","Años en que el top creció más que la mediana","Crecimiento extra medio" , "Margen extra medio"],filas_tesis)
    filas_top=[]
    mejoran=0
    for top in [5,10,20]:
        resultado=scoring.backtest(ratios,datos["pesos"],datos["umbrales"],top).dropna()
        if len(resultado)==0:
            continue
        gana,total, dif_crecimiento, dif_margen=resumen_backtest(resultado)
        if dif_crecimiento>0:
            mejoran=mejoran+1
        filas_top.append(["Top "+str(top),str(gana)+" de "+str(total), formato_puntos(dif_crecimiento),formato_puntos(dif_margen)])
    texto_top="Con tu tesis, el crecimiento del top supera a la mediana en "+str(mejoran)+" de "+str(len(filas_top))+" tamaños probados."
    tabla_top = tabla_html(["Empresas elegidas", "Años en que creció más que la mediana", "Crecimiento extra medio" ,"Margen extra medio"] ,filas_top)
    resultado =scoring.backtest(ratios, datos["pesos"],datos["umbrales"]).dropna()
    filas_elegidas= []
    for i in range(len(resultado)):
        fila=resultado.iloc[i]
        year=int(fila["year"])
        ranking_year =scoring.puntuar(ratios,datos["pesos"],datos["umbrales"],year)
        primeras=", ".join(list(ranking_year["ticker"].head(3)))
        filas_elegidas.append([str(year+1),primeras , formato_porcentaje(fila["crecimiento_top"]),formato_porcentaje(fila["crecimiento_universo"]), formato_porcentaje(fila["margen_top"]),formato_porcentaje(fila["margen_universo"])])
    filas_elegidas.reverse()
    tabla_elegidas=tabla_html(["Año medido", "3 primeras elegidas el año anterior", "Crecimiento del top", "Crecimiento mediana","Margen del top", "Margen mediana"],filas_elegidas)
    return texto_tesis, fig,tabla_tesis,texto_top, tabla_top,tabla_elegidas


@app.callback(
    Output("texto_grupos","children"),
    Output("figura_grupos", "figure"),
    Output("figura_perfil_grupos" ,"figure"),
    Output("tabla_grupos","children"),
    Input("slider_grupos","value"),
)
def mostrar_grupos(k):
    universo, centros = agrupar_empresas(k)
    texto=html.P("Con "+str(k)+" grupos, el más numeroso tiene "+str(universo["grupo"].value_counts().max())+" empresas y el más pequeño "+str(universo["grupo"].value_counts().min())+".")
    mapa=go.Figure()
    filas=[]
    for grupo in range(1,k+1):
        miembros=universo[universo["grupo"] == grupo]
        mapa.add_trace(go.Scatter(x = miembros["crecimiento_ingresos"] * 100,y=miembros["margen_ebitda"] * 100,text = miembros["ticker"],mode="markers", name="Grupo "+str(grupo),marker=dict(size=11)))
        grandes=miembros.sort_values("ingresos",ascending=False)["ticker"].head(5)
        filas.append(["Grupo "+str(grupo), str(len(miembros)),describir_grupo(centros.loc[grupo]),formato_porcentaje(miembros["crecimiento_ingresos"].median()),formato_porcentaje(miembros["margen_ebitda"].median()),formato_veces(miembros["deuda_neta_ebitda"].median()), ", ".join(list(grandes))])
    mapa.update_xaxes(title = "Crecimiento de ingresos (%)")
    mapa.update_yaxes(title="Margen EBITDA (%)")
    mapa.update_layout(height=420)
    perfil=go.Figure()
    perfil.add_trace(go.Heatmap(z= centros.values,x=list(NOMBRES_CRITERIOS.values()),y=["Grupo "+str(g) for g in centros.index],colorscale=[[0,"#e23b4a"],[0.5,"#f7f7f7"],[1,"#494fdf"]],zmid=0,colorbar=dict(title="Desviaciones")))
    perfil.update_yaxes(autorange="reversed")
    perfil.update_layout(height =420)
    tabla=tabla_html(["Grupo","Empresas","Perfil","Crecimiento", "Margen EBITDA","Deuda neta / EBITDA", "Las más grandes"] ,filas)
    return texto,mapa,perfil,tabla


@app.callback(
    Output("tabla_atipicas","children"),
    Input("url","pathname"),
)
def mostrar_atipicas(pathname):
    atipicas=buscar_atipicas(8)
    filas=[]
    for i in range(len(atipicas)):
        fila=atipicas.iloc[i]
        filas.append([str(i+1),html.Span([logo(fila["ticker"],20),dcc.Link(fila["ticker"],href="/empresa/"+fila["ticker"])]),fila["sector"],fila["motivo"],str(round(fila["rareza"],2)),str(len(lista_alertas(ratios[ratios["ticker"]==fila["ticker"]])))])
    return tabla_html(["#","Empresa","Sector","Rasgo más raro","Rareza","Alertas"],filas)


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
    ranking_1= ranking_api(respuestas_1)
    ranking_2=ranking_api(respuestas_2)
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
            estilo_fila={"backgroundColor": "#eef0fc","fontWeight": "bold"}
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
