import pandas as pd

from src.scoring import scoring

RESPUESTAS={"crecimiento": 5,"caja": 3,"deuda": 2,"capex": 3,"tamano": 4,"horizonte": 5}


def test_pesos_suman_uno():
    pesos=scoring.test_a_pesos(RESPUESTAS)
    assert abs(sum(pesos.values())-1)<0.0001


def test_importancias_no_negativas():
    for respuestas in scoring.TESIS.values():
        importancias=scoring.test_a_importancias(respuestas)
        for criterio in importancias:
            assert importancias[criterio]>=0


def test_normalizar_todo_cero():
    pesos=scoring.normalizar({"a": 0,"b": 0})
    assert pesos["a"]==0.5
    assert pesos["b"]==0.5


def test_umbral_de_tamano():
    assert scoring.test_a_umbrales(RESPUESTAS)["tamano"]=="mayor"
    respuestas=dict(RESPUESTAS,tamano=2)
    assert scoring.test_a_umbrales(respuestas)["tamano"]=="menor"


def test_poner_sector():
    df=pd.DataFrame({"ticker": ["AAPL","XXXX"]})
    df=scoring.poner_sector(df)
    assert list(df["sector"])==["Tecnología","Otros"]


def test_puntuar_ordena_y_acota():
    ratios=scoring.poner_sector(pd.read_csv(scoring.CARPETA_DATOS/"ratios.csv"))
    ranking=scoring.ranking_respuestas(ratios,RESPUESTAS)
    assert list(ranking["ranking"])==list(range(1,len(ranking)+1))
    assert ranking["score"].max()<=100
    assert ranking["score"].min()>=0
    assert list(ranking["score"])==sorted(ranking["score"],reverse=True)


def test_sector_de_sic():
    assert scoring.sector_de_sic(7372)=="Tecnología"
    assert scoring.sector_de_sic(2834)=="Salud"
    assert scoring.sector_de_sic(5812)== "Consumo discrecional"
    assert scoring.sector_de_sic(1)=="Otros"


def test_todas_las_empresas_tienen_sector():
    ratios=scoring.poner_sector(pd.read_csv(scoring.CARPETA_DATOS/"ratios.csv"))
    assert "Otros" not in list(ratios["sector"])
