from flask import Flask

from src.api.api import crear_api


def cliente():
    app=Flask(__name__)
    crear_api(app)
    return app.test_client()


def test_ranking_devuelve_top():
    respuesta=cliente().get("/api/ranking?top=5")
    assert respuesta.status_code==200
    datos=respuesta.get_json()
    assert len(datos["ranking"])==5
    assert datos["ranking"][0]["ranking"]==1


def test_tesis_existente():
    respuesta=cliente().get("/api/tesis/Growth")
    assert respuesta.status_code==200
    assert respuesta.get_json()["tesis"]=="Growth"


def test_tesis_inexistente():
    assert cliente().get("/api/tesis/Otra").status_code==404


def test_empresa_inexistente():
    assert cliente().get("/api/empresa/NOEXISTE").status_code==404


def test_empresa_en_minusculas():
    respuesta=cliente().get("/api/empresa/aapl")
    assert respuesta.status_code==200
    assert respuesta.get_json()["ticker"]=="AAPL"


def test_ranking_filtra_por_sector():
    respuesta=cliente().get("/api/ranking?top=50&sectores=Salud")
    datos=respuesta.get_json()
    assert len(datos["ranking"])>0
    for fila in datos["ranking"]:
        assert fila["sector"] =="Salud"


def test_ranking_excluye_deuda():
    respuesta =cliente().get("/api/ranking?top=100&excluir=1&deuda=1")
    for fila in respuesta.get_json()["ranking"]:
        assert fila["cumple_deuda"]==True


def test_ranking_con_pesos_propios():
    solo_margen= "/api/ranking?top=3&peso_margen_ebitda=1&peso_crecimiento_ingresos=0&peso_conversion_caja=0&peso_deuda_neta_ebitda=0&peso_capex_ventas=0&peso_ingresos=0"
    datos=cliente().get(solo_margen).get_json()
    assert abs(datos["pesos"]["margen_ebitda"]-1)<0.0001
    margenes=[]
    for fila in datos["ranking"]:
        margenes.append(fila["margen_ebitda"])
    assert margenes== sorted(margenes,reverse=True)


def test_ranking_sector_inexistente():
    respuesta=cliente().get("/api/ranking?sectores=Nada")
    assert respuesta.status_code==200
    assert respuesta.get_json()["ranking"]==[]


def test_prediccion_existente():
    respuesta=cliente().get("/api/prediccion/AAPL")
    assert respuesta.status_code==200
    assert "pred_margen_ebitda" in respuesta.get_json()


def test_prediccion_inexistente():
    assert cliente().get("/api/prediccion/NOEXISTE").status_code==404
