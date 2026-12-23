"""El Fibonacci de 1 hora usa la mecha y el sentido que indicó Jhon."""

from pathlib import Path

from analysis.niveles import analizar
from market_data.store import AlmacenVelas

RAIZ = Path(__file__).resolve().parents[1]


def test_fibonacci_1h_usa_maximo_y_minimo_de_la_mecha():
    velas = AlmacenVelas(RAIZ / "data").leer_velas("XAUUSD", "1H")
    if len(velas) < 10:
        return
    resultado = analizar(velas, incluir_fibonacci=True)
    fibo = resultado["fibonacci"]
    assert fibo is not None
    por_hora = {vela["time_utc"]: vela for vela in velas}
    assert fibo["maximo"] == por_hora[fibo["maximo_time_utc"]]["high"]
    assert fibo["minimo"] == por_hora[fibo["minimo_time_utc"]]["low"]
    assert fibo["mecha"] is True
    bajo = fibo["minimo"]
    alto = fibo["maximo"]
    rango = alto - bajo
    if fibo["sentido"] == "maximo_a_minimo":
        assert fibo["minimo_time_utc"] > fibo["maximo_time_utc"]
        assert fibo["niveles"]["1/3"] == bajo + rango / 3
        assert fibo["niveles"]["0.618"] == bajo + rango * 0.618
    else:
        assert fibo["sentido"] == "minimo_a_maximo"
        assert fibo["maximo_time_utc"] > fibo["minimo_time_utc"]
        assert fibo["niveles"]["1/3"] == alto - rango / 3
        assert fibo["niveles"]["0.618"] == alto - rango * 0.618
    texto = str(fibo).lower()
    assert "compra" not in texto
    assert "venta" not in texto


def test_fuera_de_1h_no_calcula_fibonacci():
    velas = AlmacenVelas(RAIZ / "data").leer_velas("XAUUSD", "5m")
    if not velas:
        return
    assert analizar(velas)["fibonacci"] is None
