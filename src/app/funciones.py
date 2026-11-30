import os

import pandas as pd
import plotly.graph_objects as go
from dash import html
from plotly.subplots import make_subplots
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from src.app.datos import NOMBRES_CRITERIOS,OBJETIVOS_MODELOS,TIPO_INTERES,YEAR_DATOS, detalle_modelos, metricas,ratios
from src.app.componentes import fila_kpis,formato_porcentaje, formato_puntos,formato_veces , kpi,tabla_html

os.environ["LOKY_MAX_CPU_COUNT"]=str(os.cpu_count()-1)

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
    for vista in ["ranking","modelos","comparar","grupos","csv"]:
        if pathname=="/"+vista:
            return vista
    return "test"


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
        fig.add_trace(go.Scatter(x= df["real"] * 100,y = df["prediccion"] * 100,text=df["ticker"], mode="markers",marker_color="#2f5bd3",showlegend=False),row=1, col=i+1)
        minimo=min(df["real"].min(),df["prediccion"].min()) * 100
        maximo=max(df["real"].max(), df["prediccion"].max()) * 100
        fig.add_trace(go.Scatter(x=[minimo,maximo],y=[minimo, maximo],mode="lines",line= dict(color= "#94a3b8",dash= "dash") ,showlegend = False), row=1,col = i+1)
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


def resumen_backtest(resultado):
    gana=0
    for i in range(len(resultado)):
        if resultado["crecimiento_top"].iloc[i]>resultado["crecimiento_universo"].iloc[i]:
            gana=gana+1
    dif_crecimiento = (resultado["crecimiento_top"]-resultado["crecimiento_universo"]).mean()
    dif_margen= (resultado["margen_top"]-resultado["margen_universo"]).mean()
    return gana,len(resultado) , dif_crecimiento , dif_margen


def tabla_fallos(objetivo):
    mejor=mejor_modelo(objetivo)
    df=detalle_modelos[(detalle_modelos["objetivo"] == objetivo) & (detalle_modelos["modelo"]==mejor)].copy()
    df["error"]= (df["real"]-df["prediccion"]).abs()
    df =df.sort_values("error",ascending = False).head(5)
    filas= []
    for i in range(len(df)):
        fila=df.iloc[i]
        filas.append([fila["ticker"],str(fila["year_objetivo"]),formato_porcentaje(fila["real"]),formato_porcentaje(fila["prediccion"]) , formato_puntos(fila["error"])])
    return tabla_html(["Empresa" , "Año","Dato real","Predicción","Error"] ,filas)


def agrupar_empresas(k):
    universo=ratios[ratios["year"]== YEAR_DATOS].copy()
    columnas=list(NOMBRES_CRITERIOS)
    datos=universo[columnas].copy()
    for columna in columnas:
        datos[columna] =datos[columna].fillna(datos[columna].median())
        datos[columna] =datos[columna].clip(datos[columna].quantile(0.05) , datos[columna].quantile(0.95))
    escalados= StandardScaler().fit_transform(datos)
    modelo=KMeans(n_clusters=k,n_init=10,random_state=123)
    universo["grupo"]=modelo.fit_predict(escalados)+1
    centros=pd.DataFrame(modelo.cluster_centers_,columns= columnas)
    centros.index= range(1,k+1)
    return universo , centros


def describir_grupo(centro):
    rasgos =[]
    for criterio in NOMBRES_CRITERIOS:
        adjetivos=["alto" ,"bajo"]
        if criterio=="conversion_caja":
            adjetivos=["alta" ,"baja"]
        if centro[criterio]>0.6:
            rasgos.append(NOMBRES_CRITERIOS[criterio]+" "+adjetivos[0])
        elif centro[criterio]<-0.6:
            rasgos.append(NOMBRES_CRITERIOS[criterio]+" "+adjetivos[1])
    if len(rasgos)==0:
        return "Perfil cercano a la media"
    return ", ".join(rasgos)


def buscar_atipicas(cuantas):
    universo=ratios[ratios["year"]== YEAR_DATOS].copy()
    columnas=list(NOMBRES_CRITERIOS)
    datos=universo[columnas].copy()
    for columna in columnas:
        datos[columna] =datos[columna].fillna(datos[columna].median())
    escalados= StandardScaler().fit_transform(datos)
    modelo=IsolationForest(n_estimators=200,random_state=123)
    modelo.fit(escalados)
    universo["rareza"]=-modelo.score_samples(escalados)
    escalados=pd.DataFrame(escalados,columns= columnas,index=universo.index)
    motivos=[]
    for fila in universo.index:
        criterio=escalados.loc[fila].abs().idxmax()
        if escalados.loc[fila,criterio]>0:
            motivos.append(NOMBRES_CRITERIOS[criterio]+" muy por encima de lo normal")
        else:
            motivos.append(NOMBRES_CRITERIOS[criterio]+" muy por debajo de lo normal")
    universo["motivo"]=motivos
    return universo.sort_values("rareza",ascending=False).head(cuantas)


def lista_alertas(df):
    ultima=fila_de_empresa(df)
    df=df[df["year"]<=YEAR_DATOS]
    alertas=[]
    if ultima["deuda_neta_ebitda"]>3:
        alertas.append("Deuda neta / EBITDA de "+formato_veces(ultima["deuda_neta_ebitda"])+", por encima de 3x")
    if ultima["ebitda"]>0 and ultima["conversion_caja"]<0.3:
        alertas.append("Convierte en caja menos del 30 % del EBITDA ("+formato_porcentaje(ultima["conversion_caja"])+")")
    if ultima["capex_ventas"]>0.15:
        alertas.append("Capex sobre ventas alto ("+formato_porcentaje(ultima["capex_ventas"])+")")
    if ultima["crecimiento_ingresos"]<0:
        alertas.append("Los ingresos han caído un "+formato_porcentaje(-ultima["crecimiento_ingresos"]))
    if len(df)>=2:
        antes=df["margen_ebitda"].iloc[-2]
        if ultima["margen_ebitda"]<antes-0.02:
            alertas.append("El margen EBITDA ha bajado de "+formato_porcentaje(antes)+" a "+formato_porcentaje(ultima["margen_ebitda"]))
    if ultima["ebitda"]<0:
        alertas.append("EBITDA negativo")
    return alertas

