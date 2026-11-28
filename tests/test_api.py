from flask import Flask

from api import crear_api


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
