import io
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


# =====================================================
# 1. CONFIGURACIÓN Y CONSTANTES
# =====================================================

st.set_page_config(
    page_title="Club Atlético Slytherin | Tablero Administrativo",
    page_icon="🐍",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE = Path(__file__).parent / "club.db"
CUOTA = 10000
HOY = date.today()
MES = HOY.strftime("%Y-%m")
MES_ANTERIOR = (HOY.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")

ACTIVIDADES = ["Fútbol", "Voley", "Quidditch", "Natación"]
CUPOS = {
    "Fútbol": 20,
    "Voley": 15,
    "Quidditch": 15,
    "Natación": 10,
}

MESES_ES = {
    1: "enero",
    2: "febrero",
    3: "marzo",
    4: "abril",
    5: "mayo",
    6: "junio",
    7: "julio",
    8: "agosto",
    9: "septiembre",
    10: "octubre",
    11: "noviembre",
    12: "diciembre",
}

SOCIOS_DEMO = [
    ("Martina Lopez", "Voley", "Activo", "2002-05-12"),
    ("Juan Perez", "Fútbol", "Activo", "1995-08-20"),
    ("Lucia Fernandez", "Quidditch", "Activo", "1988-03-15"),
    ("Tomas Gomez", "Fútbol", "Activo", "2005-11-09"),
    ("Camila Ruiz", "Voley", "Activo", "1999-06-24"),
    ("Nicolas Diaz", "Quidditch", "Activo", "1978-01-30"),
    ("Sofia Martinez", "Natación", "Activo", "1960-09-18"),
    ("Mateo Garcia", "Fútbol", "Activo", "2001-04-07"),
    ("Valentina Torres", "Natación", "Activo", "1992-12-02"),
    ("Bruno Romero", "Voley", "Inactivo", "1985-07-14"),
    ("Agustina Silva", "Fútbol", "Activo", "2004-02-11"),
    ("Facundo Castro", "Quidditch", "Activo", "1990-06-19"),
    ("Julieta Molina", "Voley", "Activo", "1998-10-25"),
    ("Santiago Herrera", "Fútbol", "Activo", "1972-03-08"),
    ("Florencia Rojas", "Natación", "Activo", "2007-07-16"),
    ("Lucas Medina", "Quidditch", "Activo", "1982-12-05"),
    ("Micaela Acosta", "Voley", "Activo", "1965-04-21"),
    ("Benjamin Ortiz", "Fútbol", "Activo", "2010-09-13"),
    ("Carolina Vega", "Natación", "Activo", "1975-01-27"),
    ("Franco Benitez", "Quidditch", "Activo", "1993-11-30"),
]


# =====================================================
# 2. BASE DE DATOS
# =====================================================

def conectar():
    return sqlite3.connect(BASE)


def normalizar_actividad(actividad):
    if not actividad:
        return "Fútbol"
    limpia = str(actividad).strip()
    mapa = {
        "futbol": "Fútbol",
        "fútbol": "Fútbol",
        "voley": "Voley",
        "vóley": "Voley",
        "quidditch": "Quidditch",
        "basquet": "Quidditch",
        "básquet": "Quidditch",
        "natacion": "Natación",
        "natación": "Natación",
    }
    return mapa.get(limpia.lower(), limpia)


def generar_cuotas_periodo(con, periodo, importe, vencimiento):
    socios_activos = con.execute(
        "SELECT id FROM socios WHERE estado = 'Activo'"
    ).fetchall()
    for (socio_id,) in socios_activos:
        con.execute(
            """
            INSERT OR IGNORE INTO cuotas (socio_id, periodo, importe, vencimiento)
            VALUES (?, ?, ?, ?)
            """,
            (socio_id, periodo, importe, vencimiento),
        )


def iniciar_base():
    with conectar() as con:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS socios (
                id INTEGER PRIMARY KEY,
                nombre TEXT NOT NULL,
                actividad TEXT NOT NULL,
                estado TEXT NOT NULL
            )
            """
        )

        con.execute(
            """
            CREATE TABLE IF NOT EXISTS cuotas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                socio_id INTEGER NOT NULL,
                periodo TEXT NOT NULL,
                importe INTEGER NOT NULL,
                vencimiento TEXT NOT NULL,
                UNIQUE(socio_id, periodo),
                FOREIGN KEY(socio_id) REFERENCES socios(id)
            )
            """
        )

        con.execute(
            """
            CREATE TABLE IF NOT EXISTS pagos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cuota_id INTEGER NOT NULL UNIQUE,
                fecha TEXT NOT NULL,
                importe INTEGER NOT NULL,
                FOREIGN KEY(cuota_id) REFERENCES cuotas(id)
            )
            """
        )

        columnas = [
            fila[1]
            for fila in con.execute("PRAGMA table_info(socios)").fetchall()
        ]
        if "fecha_nacimiento" not in columnas:
            con.execute("ALTER TABLE socios ADD COLUMN fecha_nacimiento TEXT")

        for variante, canonica in [
            ("Futbol", "Fútbol"),
            ("Basquet", "Quidditch"),
            ("Básquet", "Quidditch"),
            ("Natacion", "Natación"),
            ("Vóley", "Voley"),
        ]:
            con.execute(
                "UPDATE socios SET actividad = ? WHERE actividad = ?",
                (canonica, variante),
            )

        vencimiento_actual = (HOY.replace(day=1) + timedelta(days=9)).isoformat()
        vencimiento_anterior = (
            date.fromisoformat(f"{MES_ANTERIOR}-01") + timedelta(days=9)
        ).isoformat()

        for nombre, actividad, estado, nacimiento in SOCIOS_DEMO:
            actividad_ok = normalizar_actividad(actividad)
            existente = con.execute(
                "SELECT id, fecha_nacimiento FROM socios WHERE nombre = ?",
                (nombre,),
            ).fetchone()

            if existente:
                socio_id = existente[0]
                if not existente[1]:
                    con.execute(
                        "UPDATE socios SET fecha_nacimiento = ? WHERE id = ?",
                        (nacimiento, socio_id),
                    )
            else:
                cursor = con.execute(
                    """
                    INSERT INTO socios (nombre, actividad, estado, fecha_nacimiento)
                    VALUES (?, ?, ?, ?)
                    """,
                    (nombre, actividad_ok, estado, nacimiento),
                )
                socio_id = cursor.lastrowid

            if estado == "Activo":
                con.execute(
                    """
                    INSERT OR IGNORE INTO cuotas (socio_id, periodo, importe, vencimiento)
                    VALUES (?, ?, ?, ?)
                    """,
                    (socio_id, MES, CUOTA, vencimiento_actual),
                )

        generar_cuotas_periodo(con, MES, CUOTA, vencimiento_actual)

        for nombre in ["Juan Perez", "Tomas Gomez", "Nicolas Diaz"]:
            socio = con.execute(
                "SELECT id FROM socios WHERE nombre = ?",
                (nombre,),
            ).fetchone()
            if socio:
                con.execute(
                    """
                    INSERT OR IGNORE INTO cuotas (socio_id, periodo, importe, vencimiento)
                    VALUES (?, ?, ?, ?)
                    """,
                    (socio[0], MES_ANTERIOR, CUOTA, vencimiento_anterior),
                )

        for nombre in [
            "Martina Lopez",
            "Lucia Fernandez",
            "Camila Ruiz",
            "Sofia Martinez",
            "Valentina Torres",
        ]:
            socio = con.execute(
                "SELECT id FROM socios WHERE nombre = ?",
                (nombre,),
            ).fetchone()
            if socio:
                cuota = con.execute(
                    "SELECT id FROM cuotas WHERE socio_id = ? AND periodo = ?",
                    (socio[0], MES),
                ).fetchone()
                if cuota:
                    con.execute(
                        """
                        INSERT OR IGNORE INTO pagos (cuota_id, fecha, importe)
                        VALUES (?, ?, ?)
                        """,
                        (cuota[0], HOY.isoformat(), CUOTA),
                    )


iniciar_base()


# =====================================================
# 3. FUNCIONES AUXILIARES
# =====================================================

def consultar(sql, parametros=()):
    with conectar() as con:
        return pd.read_sql_query(sql, con, params=parametros)


def dinero(numero):
    if numero is None or pd.isna(numero):
        return "$0"
    return "$" + f"{int(numero):,}".replace(",", ".")


def parsear_fecha(valor):
    if valor is None or pd.isna(valor):
        return None
    texto = str(valor).strip()
    if not texto or texto.lower() in {"none", "nan", "nat"}:
        return None
    try:
        return date.fromisoformat(texto[:10])
    except ValueError:
        return None


def calcular_edad(fecha_nacimiento, hoy=HOY):
    nacimiento = parsear_fecha(fecha_nacimiento)
    if not nacimiento:
        return None
    edad = hoy.year - nacimiento.year
    if (hoy.month, hoy.day) < (nacimiento.month, nacimiento.day):
        edad -= 1
    return max(edad, 0)


def clasificar_estado_cuota(pendiente, vencimiento_dt, hoy=HOY):
    if not pendiente:
        return "Pagada"
    if vencimiento_dt is not None and vencimiento_dt < hoy:
        return "Vencida"
    return "Pendiente"


def obtener_cumpleanios_mes(df_socios, hoy=HOY):
    filas = []
    mes_nombre = MESES_ES[hoy.month]
    for _, fila in df_socios.iterrows():
        fnac = parsear_fecha(fila.get("fecha_nacimiento"))
        if fnac and fnac.month == hoy.month:
            edad_cumple = hoy.year - fnac.year
            filas.append(
                {
                    "nombre": fila["nombre"],
                    "actividad": fila["actividad"],
                    "día": fnac.day,
                    "fecha": f"{fnac.day} de {mes_nombre}",
                    "fecha_nacimiento": fnac.isoformat(),
                    "edad que cumple": edad_cumple,
                }
            )
    if not filas:
        return pd.DataFrame(
            columns=[
                "nombre",
                "actividad",
                "día",
                "fecha",
                "fecha_nacimiento",
                "edad que cumple",
            ]
        )
    return pd.DataFrame(filas).sort_values("día").reset_index(drop=True)


def obtener_historial_pagos():
    return consultar(
        """
        SELECT
            s.nombre,
            s.actividad,
            c.periodo,
            p.fecha,
            p.importe
        FROM pagos p
        JOIN cuotas c ON c.id = p.cuota_id
        JOIN socios s ON s.id = c.socio_id
        ORDER BY p.fecha DESC, p.id DESC
        """
    )


def exportar_excel(socios_df, cuotas_df, pagos_df):
    archivo = io.BytesIO()
    with pd.ExcelWriter(archivo, engine="openpyxl") as writer:
        socios_df.to_excel(writer, sheet_name="Socios", index=False)
        cuotas_df.to_excel(writer, sheet_name="Cuotas", index=False)
        pagos_df.to_excel(writer, sheet_name="Pagos", index=False)
    archivo.seek(0)
    return archivo.getvalue()


# =====================================================
# 4. CARGAR INFORMACIÓN
# =====================================================

socios = consultar("SELECT * FROM socios ORDER BY nombre")
if not socios.empty:
    socios["actividad"] = socios["actividad"].apply(normalizar_actividad)
    socios["edad"] = socios["fecha_nacimiento"].apply(calcular_edad)
else:
    socios["actividad"] = pd.Series(dtype="str")
    socios["edad"] = pd.Series(dtype="float")

socios_con_edad = socios.dropna(subset=["edad"]).copy()

cuotas = consultar(
    """
    SELECT
        c.id,
        s.id AS socio_id,
        s.nombre,
        s.actividad,
        c.periodo,
        c.importe,
        c.vencimiento,
        p.fecha AS fecha_pago,
        p.importe AS pagado
    FROM cuotas c
    JOIN socios s ON s.id = c.socio_id
    LEFT JOIN pagos p ON p.cuota_id = c.id
    ORDER BY c.vencimiento, s.nombre
    """
)

if not cuotas.empty:
    cuotas["actividad"] = cuotas["actividad"].apply(normalizar_actividad)
    cuotas["pendiente"] = cuotas["pagado"].isna()
    cuotas["vencimiento_fecha"] = cuotas["vencimiento"].apply(parsear_fecha)
    cuotas["vencida"] = cuotas.apply(
        lambda f: clasificar_estado_cuota(f["pendiente"], f["vencimiento_fecha"])
        == "Vencida",
        axis=1,
    )
    cuotas["dias_atraso"] = cuotas["vencimiento_fecha"].apply(
        lambda d: max((HOY - d).days, 0) if d else 0
    )
    cuotas["estado"] = cuotas.apply(
        lambda f: clasificar_estado_cuota(f["pendiente"], f["vencimiento_fecha"]),
        axis=1,
    )
else:
    cuotas["pendiente"] = pd.Series(dtype="bool")
    cuotas["vencida"] = pd.Series(dtype="bool")
    cuotas["dias_atraso"] = pd.Series(dtype="int")
    cuotas["estado"] = pd.Series(dtype="str")

activos = socios[socios["estado"] == "Activo"] if not socios.empty else socios
total_socios = len(socios)
socios_activos = len(activos)
socios_inactivos = len(socios[socios["estado"] == "Inactivo"]) if not socios.empty else 0
cuotas_vencidas = int(cuotas["vencida"].sum()) if not cuotas.empty else 0
cuotas_pendientes = int(cuotas["pendiente"].sum()) if not cuotas.empty else 0

pagos_mes = (
    cuotas[cuotas["fecha_pago"].fillna("").astype(str).str.startswith(MES)]
    if not cuotas.empty
    else cuotas
)
recaudacion = int(pagos_mes["pagado"].sum()) if not pagos_mes.empty else 0
deuda_total = (
    int(cuotas.loc[cuotas["pendiente"], "importe"].sum()) if not cuotas.empty else 0
)
edad_promedio = (
    round(socios_con_edad["edad"].mean(), 1) if not socios_con_edad.empty else 0
)


# =====================================================
# 5. ESTILOS VISUALES (VERDE MEDIO OSCURO Y NEGRO)
# =====================================================

st.markdown(
    """
<style>
.stApp {
    background: #0d1410;
    color: #e6f0ea;
}

h1, h2, h3 {
    color: #e8f5ee;
    font-weight: 750;
}

p, label {
    color: #c7d8ce;
}

section[data-testid="stSidebar"] {
    background: #090e0b;
    border-right: 1px solid #1f3d2b;
}

div[data-testid="stMetric"] {
    background: #121c16;
    border: 1px solid #234732;
    border-radius: 14px;
    padding: 17px;
    box-shadow: 0 3px 12px rgba(0,0,0,0.35);
}

div[data-testid="stMetricValue"] {
    color: #34915a;
    font-weight: 800;
}

.stButton button, .stDownloadButton button {
    background: #1d5c37;
    color: #f2fbf5;
    border: 1px solid #2e7d4f;
    border-radius: 9px;
    font-weight: 650;
}

.stButton button:hover, .stDownloadButton button:hover {
    background: #144227;
    color: #ffffff;
}

hr {
    border-color: #213c2c;
}

.slytherin-banner {
    width: 100%;
    min-height: 125px;
    border-radius: 15px;
    border: 1px solid #295e3e;
    background:
        repeating-linear-gradient(
            90deg,
            #1b5e37 0px,
            #1b5e37 54px,
            #0b0f0c 54px,
            #0b0f0c 108px
        );
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 22px 30px;
    box-sizing: border-box;
    margin-bottom: 18px;
    box-shadow: 0 4px 14px rgba(0,0,0,0.45);
}

.slytherin-shield {
    width: 72px;
    height: 84px;
    background: #0b0f0c;
    border: 3px solid #297a4b;
    border-radius: 8px 8px 24px 24px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #42b873;
    font-size: 20px;
    font-weight: 900;
    box-shadow: 0 2px 10px rgba(0,0,0,0.5);
}

.slytherin-banner-box {
    background: rgba(10, 15, 12, 0.92);
    border: 1px solid #245437;
    padding: 10px 18px;
    border-radius: 10px;
}

.slytherin-banner-title {
    color: #eef7f1;
    text-align: right;
    font-size: clamp(19px, 3vw, 31px);
    font-weight: 900;
    letter-spacing: 1.5px;
}

.slytherin-banner-subtitle {
    color: #42b873;
    text-align: right;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 2px;
}

.welcome-panel {
    background: #121c16;
    border: 1px solid #213f2d;
    border-left: 6px solid #1f6b3e;
    border-radius: 12px;
    padding: 24px;
    margin: 12px 0 20px 0;
    box-shadow: 0 3px 12px rgba(0,0,0,0.3);
}

.welcome-panel h2 {
    margin-top: 0;
    color: #42b873;
}
</style>
""",
    unsafe_allow_html=True,
)


# =====================================================
# 6. ENCABEZADO Y NAVEGACIÓN
# =====================================================

st.markdown(
    """
<div class="slytherin-banner">
    <div class="slytherin-shield">CAS</div>
    <div class="slytherin-banner-box">
        <div class="slytherin-banner-title">
            TABLERO ADMINISTRATIVO
        </div>
        <div class="slytherin-banner-subtitle">
            CLUB ATLÉTICO SLYTHERIN · PROYECTO ACADÉMICO
        </div>
    </div>
</div>
""",
    unsafe_allow_html=True,
)

st.sidebar.markdown("## 🐍 Club Atlético Slytherin")
st.sidebar.caption("Sistema de gestión administrativa")
st.sidebar.
