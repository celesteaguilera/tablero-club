from datetime import date

from app import (
    calcular_edad,
    clasificar_estado_cuota,
    dinero,
    obtener_cumpleanios_mes,
)
import pandas as pd


def test_dinero_formato_miles():
    assert dinero(1500000) == "$1.500.000"
    assert dinero(0) == "$0"
    assert dinero(None) == "$0"


def test_calcular_edad_cumpleanos_y_bordes():
    hoy = date(2026, 12, 2)
    # Cumple años mañana (2000-12-03 -> aún tiene 25)
    assert calcular_edad("2000-12-03", hoy=hoy) == 25
    # Cumplió ayer (2000-12-01 -> ya tiene 26)
    assert calcular_edad("2000-12-01", hoy=hoy) == 26
    # Vacía o inválida
    assert calcular_edad(None, hoy=hoy) is None
    assert calcular_edad("", hoy=hoy) is None
    assert calcular_edad("fecha-invalida", hoy=hoy) is None


def test_clasificar_estado_cuota():
    hoy = date(2026, 12, 2)
    # Sin pago y vencimiento ayer -> Vencida
    assert clasificar_estado_cuota(True, date(2026, 12, 1), hoy=hoy) == "Vencida"
    # Sin pago y vencimiento hoy -> Pendiente
    assert clasificar_estado_cuota(True, date(2026, 12, 2), hoy=hoy) == "Pendiente"
    # Con pago -> Pagada
    assert clasificar_estado_cuota(False, date(2026, 11, 10), hoy=hoy) == "Pagada"


def test_obtener_cumpleanios_mes():
    hoy = date(2026, 12, 2)
    df = pd.DataFrame(
        [
            {"nombre": "Ana", "actividad": "Voley", "fecha_nacimiento": "1995-12-15"},
            {"nombre": "Luis", "actividad": "Fútbol", "fecha_nacimiento": "1990-05-10"},
        ]
    )
    res = obtener_cumpleanios_mes(df, hoy=hoy)
    assert len(res) == 1
    assert res.iloc[0]["nombre"] == "Ana"
    assert res.iloc[0]["edad que cumple"] == 31
