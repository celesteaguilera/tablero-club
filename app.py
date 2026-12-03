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
    ("Tom Riddle", "Quidditch", "Activo", "2002-05-12"),
    ("Draco Malfoy", "Quidditch", "Activo", "1995-12-05"),
    ("Severus Snape", "Fútbol", "Activo", "1988-03-15"),
    ("Bellatrix Lestrange", "Voley", "Activo", "2005-12-18"),
    ("Lucius Malfoy", "Quidditch", "Activo", "1999-06-24"),
    ("Narcissa Malfoy", "Natación", "Activo", "1978-01-30"),
    ("Regulus Black", "Quidditch", "Activo", "1960-09-18"),
    ("Horace Slughorn", "Fútbol", "Activo", "2001-04-07"),
    ("Phineas Nigellus Black", "Natación", "Activo", "1992-07-02"),
    ("Salazar Slytherin", "Quidditch", "Inactivo", "1985-07-14"),
    ("Andromeda Tonks", "Voley", "Activo", "2004-02-11"),
    ("Merlin", "Quidditch", "Activo", "1990-06-19"),
    ("Blaise Zabini", "Quidditch", "Activo", "1998-10-25"),
    ("Pansy Parkinson", "Voley", "Activo", "1972-03-08"),
    ("Theodore Nott", "Fútbol", "Activo", "2007-07-16"),
    ("Vincent Crabbe", "Fútbol", "Activo", "1982-05-05"),
    ("Gregory Goyle", "Quidditch", "Activo", "1965-04-21"),
    ("Millicent Bulstrode", "Voley", "Activo", "2010-09-13"),
    ("Marcus Flint", "Quidditch", "Activo", "1975-01-27"),
    ("Evan Rosier", "Natación", "Activo", "1993-11-30"),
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

        for nombre in ["Tom Riddle", "Draco Malfoy", "Marcus Flint"]:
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
            "Severus Snape",
            "Narcissa Malfoy",
            "Horace Slughorn",
            "Blaise Zabini",
            "Pansy Parkinson",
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
    width: 84px;
    height: 98px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    filter: drop-shadow(0 3px 10px rgba(0, 0, 0, 0.6));
}

.slytherin-shield svg {
    width: 100%;
    height: 100%;
    display: block;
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
    <div class="slytherin-shield">
        <svg viewBox="0 0 120 140" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Escudo Club Atlético Slytherin">
            <defs>
                <linearGradient id="shieldBg" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stop-color="#184d30"/>
                    <stop offset="60%" stop-color="#0d291a"/>
                    <stop offset="100%" stop-color="#070c09"/>
                </linearGradient>
                <linearGradient id="silverRim" x1="0" y1="0" x2="1" y2="1">
                    <stop offset="0%" stop-color="#dce7e0"/>
                    <stop offset="50%" stop-color="#8fa899"/>
                    <stop offset="100%" stop-color="#42b873"/>
                </linearGradient>
            </defs>
            <path d="M12,10 L108,10 L108,68 C108,102 82,122 60,132 C38,122 12,102 12,68 Z"
                  fill="url(#shieldBg)" stroke="url(#silverRim)" stroke-width="5"/>
            <path d="M19,17 L101,17 L101,67 C101,96 79,114 60,123 C41,114 19,96 19,67 Z"
                  fill="none" stroke="#2f8554" stroke-width="1.8" opacity="0.85"/>
            <path d="M76,34 C76,24 46,24 46,36 C46,47 76,46 76,58 C76,70 44,69 44,80 C44,88 56,92 67,89"
                  fill="none" stroke="#48cf80" stroke-width="7.5" stroke-linecap="round"/>
            <path d="M76,34 C76,24 46,24 46,36 C46,47 76,46 76,58 C76,70 44,69 44,80 C44,88 56,92 67,89"
                  fill="none" stroke="#b9f5d0" stroke-width="2" stroke-linecap="round" opacity="0.75"/>
            <ellipse cx="77" cy="33" rx="7.5" ry="5.5" fill="#48cf80" stroke="#0b1810" stroke-width="1.5"/>
            <circle cx="79" cy="31.8" r="1.3" fill="#070c09"/>
            <path d="M84,33 L91,30 M84,33 L91,36" stroke="#e2f7ea" stroke-width="1.5" stroke-linecap="round"/>
            <text x="60" y="109" text-anchor="middle" fill="#eef7f1"
                  font-family="Arial, sans-serif" font-size="18" font-weight="900" letter-spacing="2">
                CAS
            </text>
        </svg>
    </div>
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
st.sidebar.divider()

pagina = st.sidebar.radio(
    "MENÚ PRINCIPAL",
    [
        "Inicio",
        "Resumen general",
        "Socios",
        "Cuotas",
        "Actividades",
        "Reportes",
    ],
)

st.sidebar.divider()
st.sidebar.caption("Proyecto académico · Datos ficticios de demostración")

st.title("Tablero Administrativo")
st.caption("Gestión de socios, cuotas, actividades y reportes del club")


# =====================================================
# 7. INICIO / BIENVENIDA
# =====================================================

if pagina == "Inicio":
    st.markdown(
        """
    <div class="welcome-panel">
        <h2>¡Bienvenido al sistema administrativo!</h2>
        <p>
            Este tablero permite organizar la información de los socios,
            controlar las cuotas, consultar las actividades deportivas
            y generar reportes de gestión.
        </p>
        <p><b>Club Atlético Slytherin · Proyecto académico con datos ficticios</b></p>
    </div>
    """,
        unsafe_allow_html=True,
    )

    st.subheader("Resumen del club")
    a, b, c, d = st.columns(4)
    a.metric("Total de socios", total_socios)
    b.metric("Socios activos", socios_activos)
    c.metric("Cuotas pendientes", cuotas_pendientes)
    d.metric("Recaudación del mes", dinero(recaudacion))

    st.divider()
    st.subheader(f"🎂 Cumpleaños de {MESES_ES[HOY.month]}")

    cumpleanios = obtener_cumpleanios_mes(socios, HOY)
    if cumpleanios.empty:
        st.info("No hay cumpleaños registrados para este mes.")
    else:
        st.dataframe(
            cumpleanios[["nombre", "actividad", "fecha", "edad que cumple"]],
            hide_index=True,
            use_container_width=True,
        )

    st.divider()
    st.subheader("Accesos rápidos")
    st.write(
        "Usá el menú lateral para ingresar al padrón de socios, "
        "registrar pagos, consultar estadísticas o descargar informes."
    )


# =====================================================
# 8. RESUMEN GENERAL
# =====================================================

elif pagina == "Resumen general":
    st.header("📊 Resumen general")
    st.caption("Indicadores principales de la institución")

    a, b, c, d = st.columns(4)
    a.metric("👥 Total de socios", total_socios)
    b.metric("✅ Socios activos", socios_activos)
    c.metric("⚠️ Cuotas vencidas", cuotas_vencidas)
    d.metric("💰 Recaudación mensual", dinero(recaudacion))

    a, b, c = st.columns(3)
    a.metric("Socios inactivos", socios_inactivos)
    b.metric("Cuotas pendientes", cuotas_pendientes)
    c.metric("Deuda total", dinero(deuda_total))

    st.divider()
    st.header("📈 Estadísticas del club")

    izquierda, derecha = st.columns(2)

    with izquierda:
        st.subheader("Socios activos por actividad")
        actividad_data = (
            activos["actividad"]
            .value_counts()
            .rename_axis("Actividad")
            .reset_index(name="Cantidad")
            if not activos.empty
            else pd.DataFrame(columns=["Actividad", "Cantidad"])
        )

        if not actividad_data.empty:
            fig = px.pie(
                actividad_data,
                names="Actividad",
                values="Cantidad",
                hole=0.48,
                color_discrete_sequence=[
                    "#c8102e",
                    "#333333",
                    "#888888",
                    "#bbbbbb",
                ],
            )
            fig.update_traces(textposition="inside", textinfo="percent+label")
            fig.update_layout(
                margin=dict(t=15, b=15, l=5, r=5),
                paper_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No hay socios activos.")

    with derecha:
        st.subheader("Estado de las cuotas")
        if not cuotas.empty:
            estados_data = (
                cuotas["estado"]
                .value_counts()
                .rename_axis("Estado")
                .reset_index(name="Cantidad")
            )
            fig = px.pie(
                estados_data,
                names="Estado",
                values="Cantidad",
                hole=0.48,
                color="Estado",
                color_discrete_map={
                    "Pagada": "#369b70",
                    "Pendiente": "#e7ad3e",
                    "Vencida": "#c8102e",
                },
            )
            fig.update_traces(textposition="inside", textinfo="percent+label")
            fig.update_layout(
                margin=dict(t=15, b=15, l=5, r=5),
                paper_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No hay cuotas registradas.")

    st.divider()
    st.header("🎂 Distribución de edades")

    if not socios_con_edad.empty:
        edades = socios_con_edad.copy()
        edades["rango_edad"] = pd.cut(
            edades["edad"],
            bins=[-1, 17, 30, 50, 120],
            labels=[
                "0 a 17 años",
                "18 a 30 años",
                "31 a 50 años",
                "Más de 50 años",
            ],
        )

        orden = [
            "0 a 17 años",
            "18 a 30 años",
            "31 a 50 años",
            "Más de 50 años",
        ]

        conteo = (
            edades["rango_edad"]
            .value_counts()
            .reindex(orden, fill_value=0)
            .rename_axis("Rango de edad")
            .reset_index(name="Cantidad")
        )

        izquierda, derecha = st.columns(2)

        with izquierda:
            fig = px.bar(
                conteo,
                x="Rango de edad",
                y="Cantidad",
                text="Cantidad",
                color="Rango de edad",
                color_discrete_sequence=[
                    "#c8102e",
                    "#555555",
                    "#999999",
                    "#cccccc",
                ],
            )
            fig.update_layout(
                showlegend=False,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                xaxis_title="Rango de edad",
                yaxis_title="Cantidad de socios",
            )
            st.plotly_chart(fig, use_container_width=True)

        with derecha:
            st.metric("Edad promedio", f"{edad_promedio} años")
            st.metric("Socios con fecha registrada", len(socios_con_edad))
            st.metric(
                "Socio de mayor edad",
                f"{int(socios_con_edad['edad'].max())} años",
            )
            st.metric(
                "Socio de menor edad",
                f"{int(socios_con_edad['edad'].min())} años",
            )

        with st.expander("Ver detalle de edades"):
            st.dataframe(
                socios_con_edad[
                    ["nombre", "fecha_nacimiento", "edad", "actividad"]
                ],
                hide_index=True,
                use_container_width=True,
            )
    else:
        st.warning("Todavía no hay fechas de nacimiento cargadas.")

    st.divider()
    st.header("💰 Evolución de ingresos")

    ingresos = consultar(
        """
        SELECT
            substr(fecha, 1, 7) AS mes,
            SUM(importe) AS total
        FROM pagos
        GROUP BY substr(fecha, 1, 7)
        ORDER BY mes
        """
    )

    if not ingresos.empty:
        ingresos["mes_dt"] = pd.to_datetime(ingresos["mes"] + "-01")
        fig = px.line(
            ingresos,
            x="mes_dt",
            y="total",
            markers=True,
            labels={"mes_dt": "Mes", "total": "Ingresos"},
        )
        fig.update_traces(
            line=dict(color="#c8102e", width=3),
            marker=dict(size=9),
        )
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            yaxis_title="Ingresos ($)",
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Todavía no hay ingresos registrados.")

    st.divider()
    st.subheader("⚠️ Deudas vencidas")

    vencidas = cuotas[cuotas["vencida"]] if not cuotas.empty else cuotas

    if vencidas.empty:
        st.success("No hay cuotas vencidas.")
    else:
        st.dataframe(
            vencidas[["nombre", "periodo", "importe", "dias_atraso", "estado"]],
            hide_index=True,
            use_container_width=True,
        )


# =====================================================
# 9. PADRÓN DE SOCIOS
# =====================================================

elif pagina == "Socios":
    st.header("👥 Padrón de socios")
    st.caption("Consulta y administración de los integrantes del club")

    with st.expander("➕ Registrar nuevo socio"):
        with st.form("formulario_socio"):
            nombre_nuevo = st.text_input("Nombre completo")
            actividad_nueva = st.selectbox("Actividad", ACTIVIDADES)
            nacimiento_nuevo = st.date_input(
                "Fecha de nacimiento",
                value=date(2000, 1, 1),
                min_value=date(1900, 1, 1),
                max_value=HOY,
            )
            estado_nuevo = st.selectbox("Estado", ["Activo", "Inactivo"])
            guardar = st.form_submit_button("Guardar socio")

        if guardar:
            if not nombre_nuevo.strip():
                st.error("Debés ingresar el nombre del socio.")
            else:
                try:
                    with conectar() as con:
                        cursor = con.execute(
                            """
                            INSERT INTO socios (nombre, actividad, estado, fecha_nacimiento)
                            VALUES (?, ?, ?, ?)
                            """,
                            (
                                nombre_nuevo.strip(),
                                actividad_nueva,
                                estado_nuevo,
                                nacimiento_nuevo.isoformat(),
                            ),
                        )
                        nuevo_id = cursor.lastrowid
                        if estado_nuevo == "Activo":
                            vencimiento = (
                                HOY.replace(day=1) + timedelta(days=9)
                            ).isoformat()
                            con.execute(
                                """
                                INSERT OR IGNORE INTO cuotas (socio_id, periodo, importe, vencimiento)
                                VALUES (?, ?, ?, ?)
                                """,
                                (nuevo_id, MES, CUOTA, vencimiento),
                            )

                    st.success("Socio registrado correctamente.")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("No se pudo registrar el socio.")

    with st.expander("🎂 Actualizar fecha de nacimiento"):
        if not socios.empty:
            opciones = dict(
                zip(
                    socios["nombre"] + " (ID " + socios["id"].astype(str) + ")",
                    socios["id"],
                )
            )
            with st.form("formulario_nacimiento"):
                seleccionado = st.selectbox("Seleccionar socio", list(opciones.keys()))
                socio_id = int(opciones[seleccionado])
                fecha_actual = socios.loc[
                    socios["id"] == socio_id, "fecha_nacimiento"
                ].iloc[0]
                fecha_inicial = parsear_fecha(fecha_actual) or date(2000, 1, 1)

                nueva_fecha = st.date_input(
                    "Fecha de nacimiento",
                    value=fecha_inicial,
                    min_value=date(1900, 1, 1),
                    max_value=HOY,
                )
                actualizar = st.form_submit_button("Actualizar fecha")

            if actualizar:
                with conectar() as con:
                    con.execute(
                        "UPDATE socios SET fecha_nacimiento = ? WHERE id = ?",
                        (nueva_fecha.isoformat(), socio_id),
                    )
                st.success("Fecha de nacimiento actualizada.")
                st.rerun()

    st.divider()
    st.subheader(f"🎂 Cumpleaños de {MESES_ES[HOY.month]}")

    cumpleanios = obtener_cumpleanios_mes(socios, HOY)
    if cumpleanios.empty:
        st.info("No hay cumpleaños registrados para este mes.")
    else:
        st.dataframe(
            cumpleanios[
                ["nombre", "actividad", "fecha", "edad que cumple"]
            ],
            hide_index=True,
            use_container_width=True,
        )

    st.divider()
    st.subheader("Listado de socios")

    busqueda = st.text_input("🔎 Buscar socio por nombre")
    filtro_actividad = st.selectbox("Filtrar por actividad", ["Todas"] + ACTIVIDADES)
    filtro_estado = st.selectbox("Filtrar por estado", ["Todos", "Activo", "Inactivo"])

    resultado = socios.copy()
    if not resultado.empty:
        if busqueda:
            resultado = resultado[
                resultado["nombre"].str.contains(busqueda, case=False, regex=False)
            ]
        if filtro_actividad != "Todas":
            resultado = resultado[resultado["actividad"] == filtro_actividad]
        if filtro_estado != "Todos":
            resultado = resultado[resultado["estado"] == filtro_estado]

    st.write(f"Socios encontrados: {len(resultado)}")
    st.dataframe(
        resultado[["id", "nombre", "actividad", "estado", "fecha_nacimiento", "edad"]],
        hide_index=True,
        use_container_width=True,
    )

    st.download_button(
        "📥 Descargar padrón CSV",
        resultado.to_csv(index=False).encode("utf-8-sig"),
        file_name="socios_slytherin.csv",
        mime="text/csv",
    )


# =====================================================
# 10. CONTROL DE CUOTAS
# =====================================================

elif pagina == "Cuotas":
    st.header("💳 Control de cuotas")
    st.caption("Consulta de pagos, deudas y movimientos")

    col_accion1, col_accion2 = st.columns([2, 1])
    with col_accion1:
        estado_filtro = st.selectbox(
            "Filtrar cuotas",
            ["Todas", "Vencida", "Pendiente", "Pagada"],
        )
    with col_accion2:
        st.write("")
        st.write("")
        if st.button(f"Generar cuotas de {MES}"):
            venc = (HOY.replace(day=1) + timedelta(days=9)).isoformat()
            with conectar() as con:
                generar_cuotas_periodo(con, MES, CUOTA, venc)
            st.success(f"Cuotas de {MES} verificadas para socios activos.")
            st.rerun()

    resultado = cuotas.copy()
    if not resultado.empty and estado_filtro != "Todas":
        resultado = resultado[resultado["estado"] == estado_filtro]

    st.dataframe(
        resultado[["nombre", "actividad", "periodo", "importe", "estado", "dias_atraso"]],
        hide_index=True,
        use_container_width=True,
    )

    st.divider()
    st.subheader("Registrar un pago")

    disponibles = cuotas[cuotas["pendiente"]].copy() if not cuotas.empty else cuotas

    if disponibles.empty:
        st.success("Todas las cuotas están pagadas.")
    else:
        opciones_cuota = {
            f"{fila['nombre']} · {fila['periodo']} ({dinero(fila['importe'])})": int(
                fila["id"]
            )
            for _, fila in disponibles.iterrows()
        }
        with st.form("formulario_pago"):
            cuota_sel = st.selectbox("Cuota pendiente", list(opciones_cuota.keys()))
            fecha_pago = st.date_input("Fecha de pago", value=HOY, max_value=HOY)
            confirmar_pago = st.form_submit_button("Registrar pago")

        if confirmar_pago:
            cuota_id = opciones_cuota[cuota_sel]
            importe_cuota = int(
                disponibles.loc[disponibles["id"] == cuota_id, "importe"].iloc[0]
            )
            try:
                with conectar() as con:
                    con.execute(
                        """
                        INSERT INTO pagos (cuota_id, fecha, importe)
                        VALUES (?, ?, ?)
                        """,
                        (cuota_id, fecha_pago.isoformat(), importe_cuota),
                    )
                st.success("Pago registrado correctamente.")
                st.rerun()
            except sqlite3.IntegrityError:
                st.warning("Esta cuota ya tiene un pago registrado.")

    st.divider()
    st.subheader("Historial de pagos")
    historial_pagos = obtener_historial_pagos()
    if historial_pagos.empty:
        st.info("No hay pagos registrados.")
    else:
        st.dataframe(historial_pagos, hide_index=True, use_container_width=True)
        st.download_button(
            "📥 Descargar historial CSV",
            historial_pagos.to_csv(index=False).encode("utf-8-sig"),
            file_name="pagos_slytherin.csv",
            mime="text/csv",
        )


# =====================================================
# 11. ACTIVIDADES
# =====================================================

elif pagina == "Actividades":
    st.header("🏆 Actividades deportivas")
    st.caption("Inscriptos activos, cupos máximos y disponibilidad")

    filas_act = []
    for act in ACTIVIDADES:
        cupo_max = CUPOS.get(act, 0)
        inscriptos = (
            int((activos["actividad"] == act).sum()) if not activos.empty else 0
        )
        disponibles_cupo = max(cupo_max - inscriptos, 0)
        filas_act.append(
            {
                "Actividad": act,
                "Inscriptos": inscriptos,
                "Cupo máximo": cupo_max,
                "Lugares disponibles": disponibles_cupo,
            }
        )

    df_act = pd.DataFrame(filas_act)
    st.dataframe(df_act, hide_index=True, use_container_width=True)

    if not df_act.empty:
        fig = px.bar(
            df_act.melt(
                id_vars="Actividad",
                value_vars=["Inscriptos", "Lugares disponibles"],
                var_name="Estado del cupo",
                value_name="Cantidad",
            ),
            x="Actividad",
            y="Cantidad",
            color="Estado del cupo",
            barmode="group",
        )
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig, use_container_width=True)


# =====================================================
# 12. REPORTES
# =====================================================

elif pagina == "Reportes":
    st.header("📁 Reportes y exportación")
    st.caption("Descarga consolidada de la información del club")

    historial_pagos = obtener_historial_pagos()
    excel_bytes = exportar_excel(socios, cuotas, historial_pagos)

    st.download_button(
        "📊 Descargar reporte completo (Excel .xlsx)",
        data=excel_bytes,
        file_name="reporte_club_atletico_slytherin.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
