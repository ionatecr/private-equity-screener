from pathlib import Path

import pandas as pd
from flask import Flask
from flask_restful import Api,Resource, abort , reqparse

from src.scoring import scoring

CARPETA_DATOS=Path(__file__).resolve().parents[2]/"data"

ratios= scoring.poner_sector(pd.read_csv(CARPETA_DATOS/"ratios.csv"))
predicciones=pd.read_csv(CARPETA_DATOS/"predicciones.csv")

COLUMNAS_RANKING=["ranking","ticker","nombre" , "sector","year" , "score","cumple_deuda", "crecimiento_ingresos", "margen_ebitda","conversion_caja","deuda_neta_ebitda","capex_ventas", "ingresos"]
for criterio in scoring.CRITERIOS:
    COLUMNAS_RANKING.append("aporte_"+criterio)
for criterio in scoring.CRITERIOS:
    COLUMNAS_RANKING.append("percentil_"+criterio)

argumentos =reqparse.RequestParser()
argumentos.add_argument("crecimiento", type=int,default=3,location= "args")
argumentos.add_argument("caja",type=int,default=3 , location="args")
argumentos.add_argument("deuda",type=int,default=3 , location="args")
argumentos.add_argument("capex",type = int,default =3, location="args")
argumentos.add_argument("tamano",type=int ,default =3, location="args")
argumentos.add_argument("horizonte",type=int,default=3, location="args")
argumentos.add_argument("top", type=int,default=10,location="args")
argumentos.add_argument("sectores",type=str,default="", location="args")
argumentos.add_argument("excluir",type =int,default=0 , location="args")
for criterio in scoring.CRITERIOS:
    argumentos.add_argument("peso_"+criterio,type = float,default=-1,location= "args")


def tabla_a_lista(df):
    df = df.round(6)
    df= df.astype(object).where(df.notna(),None)
    return df.to_dict(orient="records")


def leer_respuestas(args):
    respuestas={}
    for clave in scoring.PREGUNTAS:
        valor=args[clave]
        if valor < 1:
            valor =1
        if valor > 5:
            valor=5
        respuestas[clave]=valor
    return respuestas


class Ranking(Resource):

    def get(self):
        args=argumentos.parse_args()
        respuestas=leer_respuestas(args)
        importancias=scoring.test_a_importancias(respuestas)
        for criterio in scoring.CRITERIOS:
            if args["peso_"+criterio] >=0:
                importancias[criterio]=args["peso_"+criterio]
        pesos=scoring.normalizar(importancias)
        umbrales=scoring.test_a_umbrales(respuestas)
        year= scoring.ultimo_year_completo(ratios)
        universo=ratios
        if args["sectores"]!="":
            universo= ratios[ratios["sector"].isin(args["sectores"].split(","))]
        if len(universo)==0:
            return {"respuestas": respuestas,"pesos": pesos,"year": int(year),"ranking": []}
        ranking=scoring.puntuar(universo, pesos,umbrales,year)
        if args["excluir"]==1:
            ranking= ranking[ranking["cumple_deuda"]].copy()
            ranking["ranking"]=range(1,len(ranking)+1)
        ranking=ranking[COLUMNAS_RANKING].head(args["top"])
        return {"respuestas": respuestas, "pesos": pesos,"year": int(year),"ranking": tabla_a_lista(ranking)}


class Tesis(Resource):

    def get(self, nombre):
        if nombre not in scoring.TESIS:
            abort(404 ,message="No existe la tesis "+nombre+". Prueba con Value o Growth")
        respuestas=scoring.TESIS[nombre]
        ranking=scoring.ranking_respuestas(ratios , respuestas)
        ranking =ranking[COLUMNAS_RANKING].head(20)
        return {"tesis": nombre,"respuestas": respuestas, "ranking": tabla_a_lista(ranking)}


class Empresa(Resource):

    def get(self, ticker):
        ticker=ticker.upper()
        historico =ratios[ratios["ticker"]==ticker]
        if len(historico)==0:
            abort(404,message="No existe la empresa "+ticker)
        columnas=["year" , "ingresos","ebitda", "margen_ebitda","crecimiento_ingresos" ,"capex_ventas","conversion_caja","deuda_neta_ebitda"]
        prediccion=predicciones[predicciones["ticker"]==ticker]
        return {"ticker": ticker,"historico": tabla_a_lista(historico[columnas]),"prediccion": tabla_a_lista(prediccion)}


class Prediccion(Resource):

    def get(self, ticker):
        ticker=ticker.upper()
        prediccion=predicciones[predicciones["ticker"]==ticker]
        if len(prediccion)==0:
            abort(404,message="No hay predicción para "+ticker)
        columnas=["ticker","year_prediccion", "pred_margen_ebitda","modelo_margen_ebitda","pred_crecimiento_ingresos","modelo_crecimiento_ingresos"]
        return tabla_a_lista(prediccion[columnas])[0]


def crear_api(server):
    api = Api(server)
    api.add_resource(Ranking, "/api/ranking")
    api.add_resource(Tesis,"/api/tesis/<string:nombre>")
    api.add_resource(Empresa,"/api/empresa/<string:ticker>")
    api.add_resource(Prediccion,"/api/prediccion/<string:ticker>")
    return api


if __name__=="__main__":
    app =Flask(__name__)
    crear_api(app)
    app.run(debug = True)
