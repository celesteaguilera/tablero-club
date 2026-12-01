
import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
import io

from datetime import date, timedelta
from pathlib import Path


# =====================================================
# 1. CONFIGURACIÓN
# =====================================================

st.set_page_config(
    page_title="River Plate | Tablero Administrativo",
    page_icon="⚪",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE = Path(__file__).parent / "club.db"
CUOTA = 10000
HOY = date.today()
MES = HOY.strftime("%Y-%m")
MES_ANTERIOR = (
    HOY.replace(day=1) - timedelta(days=1)
).strftime("%Y-%m")


# =====================================================
# 2. DATOS DE DEMOSTRACIÓN
# =====================================================

SOCIOS_DEMO = [
    ("Martina Lopez", "Voley", "Activo", "2002-05-12"),
    ("Juan Perez", "Futbol", "Activo", "1995-08-20"),
    ("Lucia Fernandez", "Basquet", "Activo", "1988-03-15"),
    ("Tomas Gomez", "Futbol", "Activo", "2005-11-09"),
    ("Camila Ruiz", "Voley", "Activo", "1999-06-24"),
    ("Nicolas Diaz", "Basquet", "Activo", "1978-01-30"),
    ("Sofia Martinez", "Natacion", "Activo", "1960-09-18"),
    ("Mateo Garcia", "Futbol", "Activo", "2001-04-07"),
    ("Valentina Torres", "Natacion", "Activo", "1992-12-02"),
    ("Bruno Romero", "Voley", "Inactivo", "1985-07-14"),
    ("Agustina Silva", "Futbol", "Activo", "2004-02-11"),
    ("Facundo Castro", "Basquet", "Activo", "1990-06-19"),
    ("Julieta Molina", "Voley", "Activo", "1998-10-25"),
    ("Santiago Herrera", "Futbol", "Activo", "1972-03-08"),
    ("Florencia Rojas", "Natacion", "Activo", "2007-07-16"),
    ("Lucas Medina", "Basquet", "Activo", "1982-12-05"),
    ("Micaela Acosta", "Voley", "Activo", "1965-04-21"),
    ("Benjamin Ortiz", "Futbol", "Activo", "2010-09-13"),
    ("Carolina Vega", "Natacion", "Activo", "1975-01-27"),
    ("Franco Benitez", "Basquet", "Activo", "1993-11-30"),
]


# =====================================================
# 3. BASE DE DATOS
# =====================================================

def conectar():
    return sqlite3.connect(BASE)


def iniciar_base():
    with conectar() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS socios (
                id INTEGER PRIMARY KEY,
                nombre TEXT NOT NULL,
                actividad TEXT NOT NULL,
                estado TEXT NOT NULL
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS cuotas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                socio_id INTEGER NOT NULL,
                periodo TEXT NOT NULL,
                importe INTEGER NOT NULL,
                vencimiento TEXT NOT NULL,
                UNIQUE(socio_id, periodo),
                FOREIGN KEY(socio_id) REFERENCES socios(id)
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS pagos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cuota_id INTEGER NOT NULL UNIQUE,
                fecha TEXT NOT NULL,
                importe INTEGER NOT NULL,
                FOREIGN KEY(cuota_id) REFERENCES cuotas(id)
            )
        """)

        # Agregar fecha de nacimiento a bases anteriores.
        columnas = [
            fila[1]
            for fila in con.execute(
                "PRAGMA table_info(socios)"
            ).fetchall()
        ]

        if "fecha_nacimiento" not in columnas:
            con.execute("""
                ALTER TABLE socios
                ADD COLUMN fecha_nacimiento TEXT
            """)

        vencimiento_actual = (
            HOY.replace(day=1) + timedelta(days=9)
        ).isoformat()

        vencimiento_anterior = (
            date.fromisoformat(MES_ANTERIOR + "-01")
            + timedelta(days=9)
        ).isoformat()

        # Cargar socios de demostración sin duplicarlos.
        # No se modifican los datos de socios existentes.
        for nombre, actividad, estado, nacimiento in SOCIOS_DEMO:
            existente = con.execute("""
                SELECT id, fecha_nacimiento
                FROM socios
                WHERE nombre = ?
            """, (nombre,)).fetchone()

            if existente:
                socio_id = existente[0]

                if not existente[1]:
                    con.execute("""
                        UPDATE socios
                        SET fecha_nacimiento = ?
                        WHERE id = ?
                    """, (nacimiento, socio_id))
            else:
                cursor = con.execute("""
                    INSERT INTO socios
                    (nombre, actividad, estado, fecha_nacimiento)
                    VALUES (?, ?, ?, ?)
                """, (nombre, actividad, estado, nacimiento))

                socio_id = cursor.lastrowid

            if estado == "Activo":
                con.execute("""
                    INSERT OR IGNORE INTO cuotas
                    (socio_id, periodo, importe, vencimiento)
                    VALUES (?, ?, ?, ?)
                """, (
                    socio_id, MES, CUOTA, vencimiento_actual
                ))

        # Cuotas anteriores de demostración.
        for nombre in ["Juan Perez", "Tomas Gomez", "Nicolas Diaz"]:
            socio = con.execute("""
                SELECT id FROM socios WHERE nombre = ?
            """, (nombre,)).fetchone()

            if socio:
                con.execute("""
                    INSERT OR IGNORE INTO cuotas
                    (socio_id, periodo, importe, vencimiento)
                    VALUES (?, ?, ?, ?)
                """, (
                    socio[0], MES_ANTERIOR,
                    CUOTA, vencimiento_anterior
                ))

        # Algunos pagos de demostración.
        for nombre in [
            "Martina Lopez",
            "Lucia Fernandez",
            "Camila Ruiz",
            "Sofia Martinez",
            "Valentina Torres"
        ]:
            socio = con.execute("""
                SELECT id FROM socios WHERE nombre = ?
            """, (nombre,)).fetchone()

            if socio:
                cuota = con.execute("""
                    SELECT id FROM cuotas
                    WHERE socio_id = ? AND periodo = ?
                """, (socio[0], MES)).fetchone()

                if cuota:
                    con.execute("""
                        INSERT OR IGNORE INTO pagos
                        (cuota_id, fecha, importe)
                        VALUES (?, ?, ?)
                    """, (cuota[0], HOY.isoformat(), CUOTA))


iniciar_base()


# =====================================================
# 4. FUNCIONES AUXILIARES
# =====================================================

def consultar(sql, parametros=()):
    with conectar() as con:
        return pd.read_sql_query(sql, con, params=parametros)


def dinero(numero):
    return "$" + f"{int(numero or 0):,}".replace(",", ".")


def calcular_edad(fecha_nacimiento):
    if pd.isna(fecha_nacimiento) or not fecha_nacimiento:
        return None

    try:
        nacimiento = date.fromisoformat(str(fecha_nacimiento))
        edad = HOY.year - nacimiento.year

        if (HOY.month, HOY.day) < (
            nacimiento.month, nacimiento.day
        ):
            edad -= 1

        return edad
    except (ValueError, TypeError):
        return None


def exportar_excel(socios_df, cuotas_df, pagos_df):
    archivo = io.BytesIO()

    with pd.ExcelWriter(archivo, engine="openpyxl") as writer:
        socios_df.to_excel(
            writer, sheet_name="Socios", index=False
        )
        cuotas_df.to_excel(
            writer, sheet_name="Cuotas", index=False
        )
        pagos_df.to_excel(
            writer, sheet_name="Pagos", index=False
        )

    archivo.seek(0)
    return archivo.getvalue()


# =====================================================
# 5. CARGAR INFORMACIÓN
# =====================================================

socios = consultar("""
    SELECT * FROM socios ORDER BY nombre
""")

socios["edad"] = socios["fecha_nacimiento"].apply(calcular_edad)

socios_con_edad = socios.dropna(subset=["edad"]).copy()

cuotas = consultar("""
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
""")

cuotas["pendiente"] = cuotas["pagado"].isna()

cuotas["vencimiento_fecha"] = pd.to_datetime(
    cuotas["vencimiento"], errors="coerce"
).dt.date

cuotas["vencida"] = (
    cuotas["pendiente"]
    & (cuotas["vencimiento_fecha"] < HOY)
)

cuotas["dias_atraso"] = cuotas["vencimiento_fecha"].apply(
    lambda d: max((HOY - d).days, 0)
    if pd.notna(d) else 0
)

cuotas["estado"] = cuotas.apply(
    lambda fila:
        "Pagada" if not fila["pendiente"]
        else "Vencida" if fila["vencida"]
        else "Pendiente",
    axis=1
)

activos = socios[socios["estado"] == "Activo"]
total_socios = len(socios)
socios_activos = len(activos)
socios_inactivos = len(socios[socios["estado"] == "Inactivo"])
cuotas_vencidas = int(cuotas["vencida"].sum())
cuotas_pendientes = int(cuotas["pendiente"].sum())

pagos_mes = cuotas[
    cuotas["fecha_pago"].fillna("").astype(str).str.startswith(MES)
]

recaudacion = int(pagos_mes["pagado"].sum())
deuda_total = int(cuotas.loc[cuotas["pendiente"], "importe"].sum())

edad_promedio = (
    round(socios_con_edad["edad"].mean(), 1)
    if not socios_con_edad.empty else 0
)


# =====================================================
# 6. DISEÑO VISUAL RIVER PLATE
# =====================================================

st.markdown("""
<style>
.stApp {
    background: #f5f5f5;
}

h1, h2, h3 {
    color: #202020;
    font-weight: 750;
}

p, label {
    color: #444444;
}

section[data-testid="stSidebar"] {
    background: #eeeeee;
    border-right: 1px solid #dddddd;
}

div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #e3e3e3;
    border-radius: 14px;
    padding: 17px;
    box-shadow: 0 3px 12px rgba(0,0,0,0.045);
}

div[data-testid="stMetricValue"] {
    color: #b5122b;
    font-weight: 800;
}

.stButton button, .stDownloadButton button {
    background: #b5122b;
    color: white;
    border: none;
    border-radius: 9px;
    font-weight: 650;
}

.stButton button:hover, .stDownloadButton button:hover {
    background: #8f0e21;
    color: white;
}

hr {
    border-color: #dddddd;
}

.river-banner {
    width: 100%;
    min-height: 125px;
    border-radius: 15px;
    border: 1px solid #dedede;
    background:
        linear-gradient(
            151deg,
            #ffffff 0%,
            #ffffff 39%,
            #c8102e 39%,
            #c8102e 55%,
            #ffffff 55%,
            #ffffff 100%
        );
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 22px 30px;
    box-sizing: border-box;
    margin-bottom: 18px;
}

.river-shield {
    width: 68px;
    height: 84px;
    background: white;
    border: 3px solid #c8102e;
    border-radius: 8px 8px 24px 24px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #c8102e;
    font-size: 21px;
    font-weight: 900;
    transform: skew(-7deg);
    box-shadow: 0 2px 8px rgba(0,0,0,0.12);
}

.river-banner-title {
    color: #181818;
    text-align: right;
    font-size: clamp(19px, 3vw, 31px);
    font-weight: 900;
    letter-spacing: 1.5px;
    text-shadow: 0 1px 1px white;
}

.river-banner-subtitle {
    color: #333333;
    text-align: right;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 2px;
}

.welcome-panel {
    background: white;
    border-left: 6px solid #c8102e;
    border-radius: 12px;
    padding: 24px;
    margin: 12px 0 20px 0;
    box-shadow: 0 3px 12px rgba(0,0,0,0.04);
}

.welcome-panel h2 {
    margin-top: 0;
    color: #b5122b;
}

.small-note {
    color: #666666;
    font-size: 13px;
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# 7. BANDERA Y ENCABEZADO
# =====================================================

st.markdown("""
<div class="river-banner">
    <div class="river-shield">CARP</div>
    <div>
        <div class="river-banner-title">
            TABLERO ADMINISTRATIVO
        </div>
        <div class="river-banner-subtitle">
            CLUB ATLÉTICO RIVER PLATE · PROYECTO ACADÉMICO
        </div>
    </div>
</div>
""", unsafe_allow_html=True)


# =====================================================
# 8. NAVEGACIÓN
# =====================================================

st.sidebar.markdown("## ⚪ River Plate")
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
        "Reportes"
    ]
)

st.sidebar.divider()
st.sidebar.caption("Proyecto educativo · Grupo F")

st.title("Tablero Administrativo")
st.caption("Gestión de socios, cuotas y actividades del club")


# =====================================================
# 9. INICIO / BIENVENIDA
# =====================================================

if pagina == "Inicio":

    st.markdown("""
    <div class="welcome-panel">
        <h2>¡Bienvenido al sistema administrativo!</h2>
        <p>
            Este tablero permite organizar la información de los socios,
            controlar las cuotas, consultar las actividades deportivas
            y generar reportes de gestión.
        </p>
        <p><b>Club Atlético River Plate · Proyecto académico</b></p>
    </div>
    """, unsafe_allow_html=True)

    st.subheader("Resumen del club")

    a, b, c, d = st.columns(4)
    a.metric("Total de socios", total_socios)
    b.metric("Socios activos", socios_activos)
    c.metric("Cuotas pendientes", cuotas_pendientes)
    d.metric("Recaudación del mes", dinero(recaudacion))

    st.divider()

    st.subheader("🎂 Cumpleaños de este mes")

    cumpleanios = socios[
        socios["fecha_nacimiento"].notna()
        & (socios["fecha_nacimiento"].astype(str).str[5:7]
           == f"{HOY.month:02d}")
    ].copy()

    if cumpleanios.empty:
        st.info("No hay cumpleaños registrados para este mes.")
    else:
        cumpleanios["día"] = cumpleanios[
            "fecha_nacimiento"
        ].astype(str).str[8:10].astype(int)

        cumpleanios = cumpleanios.sort_values("día")

        cumpleanios["fecha"] = cumpleanios[
            "día"
        ].astype(str) + " de " + HOY.strftime("%B")

        cumpleanios["edad que cumple"] = cumpleanios[
            "fecha_nacimiento"
        ].apply(
            lambda f: HOY.year - date.fromisoformat(str(f)).year
        )

        st.dataframe(
            cumpleanios[
                ["nombre", "actividad", "fecha", "edad que cumple"]
            ],
            hide_index=True,
            use_container_width=True
        )

    st.divider()

    st.subheader("Accesos rápidos")
    st.write(
        "Usá el menú lateral para ingresar al padrón de socios, "
        "registrar pagos, consultar estadísticas o descargar informes."
    )


# =====================================================
# 10. RESUMEN GENERAL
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
        st.subheader("Socios por actividad")

        actividad_data = (
            activos["actividad"]
            .value_counts()
            .rename_axis("Actividad")
            .reset_index(name="Cantidad")
        )

        if not actividad_data.empty:
            fig = px.pie(
                actividad_data,
                names="Actividad",
                values="Cantidad",
                hole=0.48,
                color_discrete_sequence=[
                    "#c8102e", "#333333", "#888888",
                    "#bbbbbb", "#e3e3e3"
                ]
            )
            fig.update_traces(
                textposition="inside",
                textinfo="percent+label"
            )
            fig.update_layout(
                margin=dict(t=15, b=15, l=5, r=5),
                paper_bgcolor="rgba(0,0,0,0)"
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
                    "Vencida": "#c8102e"
                }
            )
            fig.update_traces(
                textposition="inside",
                textinfo="percent+label"
            )
            fig.update_layout(
                margin=dict(t=15, b=15, l=5, r=5),
                paper_bgcolor="rgba(0,0,0,0)"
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
                "Más de 50 años"
            ]
        )

        orden = [
            "0 a 17 años",
            "18 a 30 años",
            "31 a 50 años",
            "Más de 50 años"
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
                    "#c8102e", "#555555",
                    "#999999", "#cccccc"
                ]
            )
            fig.update_layout(
                showlegend=False,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                xaxis_title="Rango de edad",
                yaxis_title="Cantidad de socios"
            )
            st.plotly_chart(fig, use_container_width=True)

        with derecha:
            st.metric("Edad promedio", f"{edad_promedio} años")
            st.metric("Socios con fecha registrada", len(socios_con_edad))
            st.metric(
                "Socio de mayor edad",
                f"{int(socios_con_edad['edad'].max())} años"
            )
            st.metric(
                "Socio de menor edad",
                f"{int(socios_con_edad['edad'].min())} años"
            )

        with st.expander("Ver detalle de edades"):
            st.dataframe(
                socios_con_edad[
                    ["nombre", "fecha_nacimiento", "edad", "actividad"]
                ],
                hide_index=True,
                use_container_width=True
            )
    else:
        st.warning("Todavía no hay fechas de nacimiento cargadas.")

    st.divider()
    st.header("💰 Evolución de ingresos")

    ingresos = consultar("""
        SELECT
            substr(fecha, 1, 7) AS mes,
            SUM(importe) AS total
        FROM pagos
        GROUP BY substr(fecha, 1, 7)
        ORDER BY mes
    """)

    if not ingresos.empty:
        ingresos["mes"] = pd.to_datetime(ingresos["mes"] + "-01")

        fig = px.line(
            ingresos,
            x="mes",
            y="total",
            markers=True,
            labels={"mes": "Mes", "total": "Ingresos"}
        )
        fig.update_traces(
            line=dict(color="#c8102e", width=3),
            marker=dict(size=9)
        )
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            yaxis_title="Ingresos ($)"
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Todavía no hay ingresos registrados.")

    st.divider()
    st.subheader("⚠️ Deudas vencidas")

    vencidas = cuotas[cuotas["vencida"]]

    if vencidas.empty:
        st.success("No hay cuotas vencidas.")
    else:
        st.dataframe(
            vencidas[
                ["nombre", "periodo", "importe", "dias_atraso", "estado"]
            ],
            hide_index=True,
            use_container_width=True
        )


# =====================================================
# 11. PADRÓN DE SOCIOS
# =====================================================

elif pagina == "Socios":

    st.header("👥 Padrón de socios")
    st.caption("Consulta y administración de los integrantes del club")

    with st.expander("➕ Registrar nuevo socio"):
        with st.form("formulario_socio"):
            nombre_nuevo = st.text_input("Nombre completo")

            actividad_nueva = st.selectbox(
                "Actividad",
                ["Fútbol", "Voley", "Básquet", "Natación"]
            )

            nacimiento_nuevo = st.date_input(
                "Fecha de nacimiento",
                value=date(2000, 1, 1),
                min_value=date(1900, 1, 1),
                max_value=HOY
            )

            estado_nuevo = st.selectbox(
                "Estado", ["Activo", "Inactivo"]
            )

            guardar = st.form_submit_button("Guardar socio")

        if guardar:
            if not nombre_nuevo.strip():
                st.error("Debés ingresar el nombre del socio.")
            else:
                try:
                    with conectar() as con:
                        cursor = con.execute("""
                            INSERT INTO socios
                            (nombre, actividad, estado, fecha_nacimiento)
                            VALUES (?, ?, ?, ?)
                        """, (
                            nombre_nuevo.strip(),
                            actividad_nueva,
                            estado_nuevo,
                            nacimiento_nuevo.isoformat()
                        ))

                        nuevo_id = cursor.lastrowid

                        if estado_nuevo == "Activo":
                            vencimiento = (
                                HOY.replace(day=1) + timedelta(days=9)
                            ).isoformat()

                            con.execute("""
                                INSERT OR IGNORE INTO cuotas
                                (socio_id, periodo, importe, vencimiento)
                                VALUES (?, ?, ?, ?)
                            """, (nuevo_id, MES, CUOTA, vencimiento))

                    st.success("Socio registrado correctamente.")
                    st.rerun()

                except sqlite3.IntegrityError:
                    st.error("No se pudo registrar el socio.")

    with st.expander("🎂 Actualizar fecha de nacimiento"):
        opciones = dict(zip(
            socios["nombre"] + " (ID " + socios["id"].astype(str) + ")",
            socios["id"]
        ))

        if opciones:
            with st.form("formulario_nacimiento"):
                seleccionado = st.selectbox(
                    "Seleccionar socio", list(opciones.keys())
                )
                socio_id = int(opciones[seleccionado])

                fecha_actual = socios.loc[
                    socios["id"] == socio_id,
                    "fecha_nacimiento"
                ].iloc[0]

                if pd.notna(fecha_actual) and fecha_actual:
                    fecha_inicial = date.fromisoformat(fecha_actual)
                else:
                    fecha_inicial = date(2000, 1, 1)

                nueva_fecha = st.date_input(
                    "Fecha de nacimiento",
                    value=fecha_inicial,
                    min_value=date(1900, 1, 1),
                    max_value=HOY
                )

                actualizar = st.form_submit_button("Actualizar fecha")

            if actualizar:
                with conectar() as con:
                    con.execute("""
                        UPDATE socios
                        SET fecha_nacimiento = ?
                        WHERE id = ?
                    """, (nueva_fecha.isoformat(), socio_id))

                st.success("Fecha de nacimiento actualizada.")
                st.rerun()

    st.divider()
    st.subheader("🎂 Cumpleaños del mes")

    cumpleanios = socios[
        socios["fecha_nacimiento"].notna()
        & (socios["fecha_nacimiento"].astype(str).str[5:7]
           == f"{HOY.month:02d}")
    ].copy()

    if cumpleanios.empty:
        st.info("No hay cumpleaños registrados para este mes.")
    else:
        cumpleanios["día"] = cumpleanios[
            "fecha_nacimiento"
        ].astype(str).str[8:10].astype(int)

        cumpleanios = cumpleanios.sort_values("día")
        cumpleanios["edad que cumple"] = cumpleanios[
            "fecha_nacimiento"
        ].apply(
            lambda f: HOY.year - date.fromisoformat(str(f)).year
        )

        st.dataframe(
            cumpleanios[
                ["nombre", "actividad", "fecha_nacimiento", "edad que cumple"]
            ],
            hide_index=True,
            use_container_width=True
        )

    st.divider()
    st.subheader("Listado de socios")

    busqueda = st.text_input("🔎 Buscar socio por nombre")

    actividades = sorted(socios["actividad"].dropna().unique().tolist())

    filtro_actividad = st.selectbox(
        "Filtrar por actividad", ["Todas"] + actividades
    )

    filtro_estado = st.selectbox(
        "Filtrar por estado", ["Todos", "Activo", "Inactivo"]
    )

    resultado = socios.copy()

    if busqueda:
        resultado = resultado[
            resultado["nombre"].str.contains(
                busqueda, case=False, regex=False
            )
        ]

    if filtro_actividad != "Todas":
        resultado = resultado[
            resultado["actividad"] == filtro_actividad
        ]

    if filtro_estado != "Todos":
        resultado = resultado[
            resultado["estado"] == filtro_estado
        ]

    st.write(f"Socios encontrados: {len(resultado)}")

    st.dataframe(
        resultado[
            [
                "id", "nombre", "actividad",
                "estado", "fecha_nacimiento", "edad"
            ]
        ],
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "📥 Descargar padrón CSV",
        resultado.to_csv(index=False).encode("utf-8-sig"),
        file_name="socios_river_plate.csv",
        mime="text/csv"
    )


# =====================================================
# 12. CONTROL DE CUOTAS
# =====================================================

elif pagina == "Cuotas":

    st.header("💳 Control de cuotas")
    st.caption("Consulta de pagos, deudas y movimientos")

    estado_filtro = st.selectbox(
        "Filtrar cuotas",
        ["Todas", "Vencida", "Pendiente", "Pagada"]
    )

    resultado = cuotas.copy()

    if estado_filtro != "Todas":
        resultado = resultado[
            resultado["estado"] == estado_filtro
        ]

    st.dataframe(
        resultado[
            [
                "nombre", "actividad", "periodo",
                "importe", "estado", "dias_atraso"
            ]
        ],
        hide_index=True,
        use_container_width=True
    )

    st.divider()
    st.subheader("Registrar un pago")

    disponibles = cuotas[cuotas["pendiente"]].copy()

    if disponibles.empty:
        st.success("Todas las cuotas están pagadas.")
    else:
        disponibles["etiqueta"] = disponibles.apply(
            lambda fila:
                f"{fila['nombre']} | {fila['periodo']} | "
                f"{dinero(fila['importe'])}",
            axis=1
        )

        opciones = dict(zip(
            disponibles["etiqueta"], disponibles["id"]
        ))

        with st.form("formulario_pago"):
            seleccion = st.selectbox(
                "Seleccionar cuota pendiente", list(opciones.keys())
            )
            fecha_pago = st.date_input(
                "Fecha del pago", value=HOY, max_value=HOY
            )
            confirmar = st.form_submit_button("Registrar pago")

        if confirmar:
            cuota_id = int(opciones[seleccion])

            importe = int(
                disponibles.loc[
                    disponibles["id"] == cuota_id, "importe"
                ].iloc[0]
            )

            try:
                with conectar() as con:
                    con.execute("""
                        INSERT INTO pagos (cuota_id, fecha, importe)
                        VALUES (?, ?, ?)
                    """, (cuota_id, fecha_pago.isoformat(), importe))

                st.success("Pago registrado correctamente.")
                st.rerun()

            except sqlite3.IntegrityError:
                st.error("Esta cuota ya tiene un pago registrado.")

    st.divider()
    st.subheader("📋 Historial de pagos")

    historial = consultar("""
        SELECT
            s.nombre,
            c.periodo,
            p.fecha,
            p.importe
        FROM pagos p
        JOIN cuotas c ON c.id = p.cuota_id
        JOIN socios s ON s.id = c.socio_id
        ORDER BY p.fecha DESC, p.id DESC
    """)

    st.dataframe(
        historial,
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "📥 Descargar historial CSV",
        historial.to_csv(index=False).encode("utf-8-sig"),
        file_name="pagos_river_plate.csv",
        mime="text/csv"
    )


# =====================================================
# 13. ACTIVIDADES
# =====================================================

elif pagina == "Actividades":

    st.header("⚽ Actividades deportivas")
    st.caption("Participación y disponibilidad de cupos")

    cupos = {
        "Fútbol": 20,
        "Voley": 15,
        "Básquet": 15,
        "Natación": 10
    }

    resumen = []

    for actividad, cupo in cupos.items():
        cantidad = len(
            activos[activos["actividad"] == actividad]
        )

        resumen.append({
            "Actividad": actividad,
            "Inscriptos": cantidad,
            "Cupo": cupo,
            "Disponibles": max(cupo - cantidad, 0)
        })

    tabla = pd.DataFrame(resumen)

    st.dataframe(
        tabla,
        hide_index=True,
        use_container_width=True
    )

    st.subheader("📊 Inscriptos por actividad")

    fig = px.bar(
        tabla,
        x="Actividad",
        y="Inscriptos",
        text="Inscriptos",
        color="Actividad",
        color_discrete_sequence=[
            "#c8102e", "#444444", "#888888", "#bbbbbb"
        ]
    )

    fig.update_layout(
        showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis_title="Actividad",
        yaxis_title="Cantidad de socios"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.divider()

    actividad_elegida = st.selectbox(
        "Consultar inscriptos de", list(cupos.keys())
    )

    st.dataframe(
        activos[activos["actividad"] == actividad_elegida][
            ["nombre", "actividad", "edad"]
        ],
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "📥 Descargar resumen de actividades",
        tabla.to_csv(index=False).encode("utf-8-sig"),
        file_name="actividades_river_plate.csv",
        mime="text/csv"
    )


# =====================================================
# 14. REPORTES
# =====================================================

elif pagina == "Reportes":

    st.header("📁 Reportes y descargas")
    st.caption("Exportación de información administrativa")

    socios_reporte = socios.copy()

    cuotas_reporte = cuotas[
        [
            "id", "socio_id", "nombre", "actividad",
            "periodo", "importe", "vencimiento", "estado",
            "fecha_pago", "pagado", "dias_atraso"
        ]
    ].copy()

    pagos_reporte = consultar("""
        SELECT
            p.id,
            s.nombre,
            c.periodo,
            p.fecha,
            p.importe
        FROM pagos p
        JOIN cuotas c ON c.id = p.cuota_id
        JOIN socios s ON s.id = c.socio_id
        ORDER BY p.fecha DESC
    """)

    st.subheader("Descargar información")

    col1, col2 = st.columns(2)

    with col1:
        st.download_button(
            "📥 Descargar padrón de socios",
            socios_reporte.to_csv(
                index=False
            ).encode("utf-8-sig"),
            file_name="reporte_socios.csv",
            mime="text/csv",
            use_container_width=True
        )

    with col2:
        st.download_button(
            "📥 Descargar cuotas",
            cuotas_reporte.to_csv(
                index=False
            ).encode("utf-8-sig"),
            file_name="reporte_cuotas.csv",
            mime="text/csv",
            use_container_width=True
        )

    st.divider()

    st.subheader("Informe completo en Excel")

    excel = exportar_excel(
        socios_reporte,
        cuotas_reporte,
        pagos_reporte
    )

    st.download_button(
        "📊 Descargar informe Excel completo",
        data=excel,
        file_name="informe_administrativo_river_plate.xlsx",
        mime=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
        use_container_width=True
    )

    st.caption(
        "El archivo Excel incluye tres hojas: Socios, Cuotas y Pagos."
    )

    st.divider()
    st.subheader("Vista previa de los datos")

    with st.expander("Ver socios"):
        st.dataframe(
            socios_reporte,
            hide_index=True,
            use_container_width=True
        )

    with st.expander("Ver cuotas"):
        st.dataframe(
            cuotas_reporte,
            hide_index=True,
            use_container_width=True
        )

    with st.expander("Ver pagos"):
        st.dataframe(
            pagos_reporte,
            hide_index=True,
            use_container_width=True
        )


# =====================================================
# 15. PIE DE PÁGINA
# =====================================================

st.divider()

st.markdown(
    """
    <p class="small-note" style="text-align:center;">
        ⚪🔴 Grupo F · Tablero de gestión administrativa
        · Proyecto educativo independiente
    </p>
    """,
    unsafe_allow_html=True
)
