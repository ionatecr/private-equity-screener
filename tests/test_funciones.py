from src.app.datos import YEAR_DATOS,ratios
from src.app.funciones import agrupar_empresas , buscar_atipicas , lista_alertas,ticker_de_url, vista_de_url


def test_ticker_de_url():
    assert ticker_de_url("/empresa/AAPL")=="AAPL"
    assert ticker_de_url("/ranking") is None


def test_vista_de_url():
    assert vista_de_url("/")=="test"
    assert vista_de_url("/empresa/AAPL")=="empresa"
    assert vista_de_url("/grupos")=="grupos"


def test_grupos_cubren_el_universo():
    universo,centros=agrupar_empresas(3)
    assert len(centros)==3
    assert set(universo["grupo"])=={1,2,3}
    assert len(universo)==len(ratios[ratios["year"]==YEAR_DATOS])


def test_atipicas_ordenadas():
    atipicas=buscar_atipicas(5)
    assert len(atipicas)==5
    rarezas=list(atipicas["rareza"])
    assert rarezas==sorted(rarezas,reverse=True)


def test_alertas_son_texto():
    for ticker in ["AAPL","KHC"]:
        alertas=lista_alertas(ratios[ratios["ticker"]==ticker])
        for alerta in alertas:
            assert isinstance(alerta,str)
