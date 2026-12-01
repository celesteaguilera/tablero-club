
import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px

from datetime import date, timedelta
from pathlib import Path


# =====================================================
# 1. CONFIGURACION
# =====================================================

st.set_page_config(
    page_title="Tablero Administrativo del Club",
    page_icon="📊",
    layout="wide"
)

BASE = Path(__file__).parent / "club.db"
CUOTA = 10000
HOY = date.today()
MES = HOY.strftime("%Y-%m")

MES_ANTERIOR = (
    HOY.replace(day=1) - timedelta(days=1)
).strftime("%Y-%m")


# =====================================================
# 2. SOCIOS DE DEMOSTRACION
# =====================================================

# Datos ficticios para demostracion academica.
# Las fechas permiten calcular las edades automaticamente.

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
# 3. CONEXION A LA BASE DE DATOS
# =====================================================

def conectar():
    return sqlite3.connect(BASE)


def calcular_edad(fecha_nacimiento):

    if pd.isna(fecha_nacimiento) or not fecha_nacimiento:
        return None

    try:
        nacimiento = date.fromisoformat(
            str(fecha_nacimiento)
        )

        edad = HOY.year - nacimiento.year

        if (HOY.month, HOY.day) < (
            nacimiento.month, nacimiento.day
        ):
            edad -= 1

        return edad

    except (ValueError, TypeError):
        return None


def iniciar_base():

    with conectar() as con:

        # Tabla de socios

        con.execute("""
            CREATE TABLE IF NOT EXISTS socios (
                id INTEGER PRIMARY KEY,
                nombre TEXT NOT NULL,
                actividad TEXT NOT NULL,
                estado TEXT NOT NULL
            )
        """)

        # Tabla de cuotas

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

        # Tabla de pagos

        con.execute("""
            CREATE TABLE IF NOT EXISTS pagos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cuota_id INTEGER NOT NULL UNIQUE,
                fecha TEXT NOT NULL,
                importe INTEGER NOT NULL,
                FOREIGN KEY(cuota_id) REFERENCES cuotas(id)
            )
        """)

        # Migracion: incorporar fecha de nacimiento
        # sin eliminar la informacion existente.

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

        # Insertar o completar los 20 socios.
        # No duplicar socios existentes ni reemplazar
        # sus datos de nacimiento si ya estan cargados.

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
                """, (
                    nombre,
                    actividad,
                    estado,
                    nacimiento
                ))

                socio_id = cursor.lastrowid

            # Crear cuota del mes actual si no existe.

            if estado == "Activo":

                con.execute("""
                    INSERT OR IGNORE INTO cuotas
                    (socio_id, periodo, importe, vencimiento)
                    VALUES (?, ?, ?, ?)
                """, (
                    socio_id,
                    MES,
                    CUOTA,
                    vencimiento_actual
                ))

        # Algunas cuotas anteriores para demostracion.

        for nombre in [
            "Juan Perez",
            "Tomas Gomez",
            "Nicolas Diaz"
        ]:

            socio = con.execute("""
                SELECT id FROM socios
                WHERE nombre = ?
            """, (nombre,)).fetchone()

            if socio:

                con.execute("""
                    INSERT OR IGNORE INTO cuotas
                    (socio_id, periodo, importe, vencimiento)
                    VALUES (?, ?, ?, ?)
                """, (
                    socio[0],
                    MES_ANTERIOR,
                    CUOTA,
                    vencimiento_anterior
                ))

        # Registrar pagos ficticios de algunas cuotas
        # solamente si todavia no tienen un pago.

        for nombre in [
            "Martina Lopez",
            "Lucia Fernandez",
            "Camila Ruiz",
            "Sofia Martinez",
            "Valentina Torres"
        ]:

            socio = con.execute("""
                SELECT id FROM socios
                WHERE nombre = ?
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
                    """, (
                        cuota[0],
                        HOY.isoformat(),
                        CUOTA
                    ))


iniciar_base()


# =====================================================
# 4. FUNCIONES DE CONSULTA
# =====================================================

def consultar(sql, parametros=()):

    with conectar() as con:

        return pd.read_sql_query(
            sql,
            con,
            params=parametros
        )


def dinero(numero):

    return "$" + f"{int(numero):,}".replace(",", ".")


# =====================================================
# 5. CARGAR SOCIOS
# =====================================================

socios = consultar("""
    SELECT *
    FROM socios
    ORDER BY nombre
""")

socios["edad"] = socios["fecha_nacimiento"].apply(
    calcular_edad
)

socios_con_edad = socios.dropna(
    subset=["edad"]
).copy()


# =====================================================
# 6. CARGAR CUOTAS Y PAGOS
# =====================================================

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
    cuotas["vencimiento"],
    errors="coerce"
).dt.date

cuotas["vencida"] = (
    cuotas["pendiente"]
    & (cuotas["vencimiento_fecha"] < HOY)
)

cuotas["dias_atraso"] = cuotas[
    "vencimiento_fecha"
].apply(
    lambda d: max((HOY - d).days, 0)
    if pd.notna(d) else 0
)

cuotas["estado"] = cuotas.apply(
    lambda fila: (
        "Pagada" if not fila["pendiente"]
        else "Vencida" if fila["vencida"]
        else "Pendiente"
    ),
    axis=1
)


# =====================================================
# 7. INDICADORES GENERALES
# =====================================================

activos = socios[
    socios["estado"] == "Activo"
]

total_socios = len(socios)

socios_activos = len(activos)

socios_inactivos = len(
    socios[socios["estado"] == "Inactivo"]
)

cuotas_vencidas = int(
    cuotas["vencida"].sum()
)

cuotas_pendientes = int(
    cuotas["pendiente"].sum()
)

pagos_mes = cuotas[
    cuotas["fecha_pago"]
    .fillna("")
    .astype(str)
    .str.startswith(MES)
]

recaudacion = int(
    pagos_mes["pagado"].sum()
)

deuda_total = int(
    cuotas.loc[
        cuotas["pendiente"],
        "importe"
    ].sum()
)

edad_promedio = (
    round(socios_con_edad["edad"].mean(), 1)
    if not socios_con_edad.empty
    else 0
)


# =====================================================
# 8. ESTILO VISUAL
# =====================================================

st.markdown("""
<style>

.stApp {
    background-color: #f5f7fc;
}

h1, h2, h3 {
    color: #263b70;
    font-weight: 700;
}

p, label {
    color: #45516b;
}

section[data-testid="stSidebar"] {
    background-color: #e9edf8;
}

div[data-testid="stMetric"] {
    background: #ffffff;
    border: 1px solid #e1e6f0;
    border-radius: 16px;
    padding: 18px;
    box-shadow: 0 3px 12px rgba(30, 50, 90, 0.06);
}

div[data-testid="stMetricValue"] {
    color: #263b70;
    font-weight: 800;
}

div[data-testid="stDataFrame"] {
    border-radius: 12px;
}

.stButton button {
    background-color: #344f91;
    color: white;
    border-radius: 10px;
    border: none;
}

.stButton button:hover {
    background-color: #243968;
    color: white;
}

hr {
    border-color: #dfe4ef;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# 9. MENU DE NAVEGACION
# =====================================================

st.sidebar.title("🏛️ Gestion Administrativa")
st.sidebar.caption("Proyecto Grupo F")
st.sidebar.caption("Sistema de gestion del club")

pagina = st.sidebar.radio(
    "Navegacion",
    [
        "Resumen general",
        "Socios",
        "Cuotas",
        "Actividades"
    ]
)

st.title("Tablero Administrativo")

st.caption(
    "Administracion de socios, cuotas y actividades"
)

st.info(
    "Prototipo educativo con datos ficticios."
)


# =====================================================
# 10. RESUMEN GENERAL
# =====================================================

if pagina == "Resumen general":

    st.header("📊 Resumen general")

    st.caption(
        "Indicadores principales de la institucion"
    )

    # TARJETAS DE INDICADORES

    a, b, c, d = st.columns(4)

    a.metric(
        "👥 Total de socios",
        total_socios
    )

    b.metric(
        "✅ Socios activos",
        socios_activos
    )

    c.metric(
        "⚠️ Cuotas vencidas",
        cuotas_vencidas
    )

    d.metric(
        "💰 Recaudacion mensual",
        dinero(recaudacion)
    )

    a, b, c = st.columns(3)

    a.metric(
        "Socios inactivos",
        socios_inactivos
    )

    b.metric(
        "Cuotas pendientes",
        cuotas_pendientes
    )

    c.metric(
        "Deuda total",
        dinero(deuda_total)
    )

    st.divider()

    # GRAFICOS CIRCULARES

    st.header("📈 Estadisticas del club")

    izquierda, derecha = st.columns(2)

    # SOCIOS POR ACTIVIDAD

    with izquierda:

        st.subheader("🏅 Socios por actividad")

        actividad_data = (
            activos["actividad"]
            .value_counts()
            .rename_axis("Actividad")
            .reset_index(name="Cantidad")
        )

        if not actividad_data.empty:

            fig_actividad = px.pie(
                actividad_data,
                names="Actividad",
                values="Cantidad",
                hole=0.48,
                color_discrete_sequence=[
                    "#344f91",
                    "#6685c4",
                    "#91a8d8",
                    "#b9c9e9",
                    "#d8e1f2"
                ]
            )

            fig_actividad.update_traces(
                textposition="inside",
                textinfo="percent+label",
                hovertemplate=(
                    "<b>%{label}</b><br>"
                    "Socios: %{value}<br>"
                    "Porcentaje: %{percent}"
                    "<extra></extra>"
                )
            )

            fig_actividad.update_layout(
                showlegend=True,
                legend_title_text="Actividad",
                margin=dict(
                    t=20, b=20, l=10, r=10
                ),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)"
            )

            st.plotly_chart(
                fig_actividad,
                use_container_width=True
            )

        else:

            st.info("No hay socios activos.")

    # ESTADO DE LAS CUOTAS

    with derecha:

        st.subheader("💳 Estado de las cuotas")

        if not cuotas.empty:

            estados_data = (
                cuotas["estado"]
                .value_counts()
                .rename_axis("Estado")
                .reset_index(name="Cantidad")
            )

            fig_cuotas = px.pie(
                estados_data,
                names="Estado",
                values="Cantidad",
                hole=0.48,
                color="Estado",
                color_discrete_map={
                    "Pagada": "#35a879",
                    "Pendiente": "#e9b44c",
                    "Vencida": "#d95d5d"
                }
            )

            fig_cuotas.update_traces(
                textposition="inside",
                textinfo="percent+label",
                hovertemplate=(
                    "<b>%{label}</b><br>"
                    "Cuotas: %{value}<br>"
                    "Porcentaje: %{percent}"
                    "<extra></extra>"
                )
            )

            fig_cuotas.update_layout(
                showlegend=True,
                legend_title_text="Estado",
                margin=dict(
                    t=20, b=20, l=10, r=10
                ),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)"
            )

            st.plotly_chart(
                fig_cuotas,
                use_container_width=True
            )

        else:

            st.info("No hay cuotas registradas.")

    st.divider()

    # DISTRIBUCION DE EDADES

    st.header("🎂 Distribucion de edades")

    if not socios_con_edad.empty:

        edades = socios_con_edad.copy()

        edades["rango_edad"] = pd.cut(
            edades["edad"],
            bins=[-1, 17, 30, 50, 120],
            labels=[
                "0 a 17 años",
                "18 a 30 años",
                "31 a 50 años",
                "Mas de 50 años"
            ]
        )

        conteo_edades = (
            edades["rango_edad"]
            .value_counts()
            .reindex([
                "0 a 17 años",
                "18 a 30 años",
                "31 a 50 años",
                "Mas de 50 años"
            ], fill_value=0)
            .rename_axis("Rango de edad")
            .reset_index(name="Cantidad")
        )

        izquierda, derecha = st.columns(2)

        with izquierda:

            st.subheader("Socios por rango de edad")

            fig_edades = px.bar(
                conteo_edades,
                x="Rango de edad",
                y="Cantidad",
                text="Cantidad",
                color="Cantidad",
                color_continuous_scale="Blues"
            )

            fig_edades.update_layout(
                showlegend=False,
                coloraxis_showscale=False,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                xaxis_title="Rango de edad",
                yaxis_title="Cantidad de socios"
            )

            st.plotly_chart(
                fig_edades,
                use_container_width=True
            )

        with derecha:

            st.subheader("Indicadores de edades")

            st.metric(
                "Edad promedio",
                f"{edad_promedio} años"
            )

            st.metric(
                "Socios con fecha registrada",
                len(socios_con_edad)
            )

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
                    [
                        "nombre",
                        "fecha_nacimiento",
                        "edad",
                        "actividad"
                    ]
                ],
                hide_index=True,
                use_container_width=True
            )

    else:

        st.warning(
            "Todavia no hay fechas de nacimiento cargadas."
        )

    st.divider()

    # INGRESOS MENSUALES

    st.header("💰 Evolucion de ingresos")

    ingresos = consultar("""
        SELECT
            substr(fecha, 1, 7) AS mes,
            SUM(importe) AS total
        FROM pagos
        GROUP BY substr(fecha, 1, 7)
        ORDER BY mes
    """)

    if not ingresos.empty:

        ingresos["mes"] = pd.to_datetime(
            ingresos["mes"] + "-01"
        )

        fig_ingresos = px.line(
            ingresos,
            x="mes",
            y="total",
            markers=True,
            labels={
                "mes": "Mes",
                "total": "Ingresos"
            }
        )

        fig_ingresos.update_traces(
            line=dict(
                color="#344f91",
                width=3
            ),
            marker=dict(size=9)
        )

        fig_ingresos.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis_title="Mes",
            yaxis_title="Ingresos ($)"
        )

        st.plotly_chart(
            fig_ingresos,
            use_container_width=True
        )

    else:

        st.info(
            "Todavia no hay ingresos registrados."
        )

    st.divider()

    # DEUDAS VENCIDAS

    st.subheader("⚠️ Deudas vencidas")

    vencidas = cuotas[
        cuotas["vencida"]
    ].copy()

    if vencidas.empty:

        st.success("No hay cuotas vencidas.")

    else:

        st.dataframe(
            vencidas[
                [
                    "nombre",
                    "periodo",
                    "importe",
                    "dias_atraso",
                    "estado"
                ]
            ],
            hide_index=True,
            use_container_width=True
        )


# =====================================================
# 11. PADRON DE SOCIOS
# =====================================================

elif pagina == "Socios":

    st.header("👥 Padron de socios")

    st.caption(
        "Consulta y administracion de los integrantes del club"
    )

    # REGISTRAR SOCIO

    with st.expander("➕ Registrar nuevo socio"):

        with st.form("formulario_socio"):

            nombre_nuevo = st.text_input(
                "Nombre completo"
            )

            actividad_nueva = st.selectbox(
                "Actividad",
                [
                    "Futbol",
                    "Voley",
                    "Basquet",
                    "Natacion"
                ]
            )

            nacimiento_nuevo = st.date_input(
                "Fecha de nacimiento",
                value=date(2000, 1, 1),
                min_value=date(1900, 1, 1),
                max_value=HOY
            )

            estado_nuevo = st.selectbox(
                "Estado",
                ["Activo", "Inactivo"]
            )

            guardar_socio = st.form_submit_button(
                "Guardar socio"
            )

        if guardar_socio:

            if not nombre_nuevo.strip():

                st.error(
                    "Debes ingresar el nombre del socio."
                )

            else:

                try:

                    with conectar() as con:

                        cursor = con.execute("""
                            INSERT INTO socios
                            (
                                nombre,
                                actividad,
                                estado,
                                fecha_nacimiento
                            )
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
                                HOY.replace(day=1)
                                + timedelta(days=9)
                            ).isoformat()

                            con.execute("""
                                INSERT OR IGNORE INTO cuotas
                                (
                                    socio_id,
                                    periodo,
                                    importe,
                                    vencimiento
                                )
                                VALUES (?, ?, ?, ?)
                            """, (
                                nuevo_id,
                                MES,
                                CUOTA,
                                vencimiento
                            ))

                    st.success(
                        "Socio registrado correctamente."
                    )

                    st.rerun()

                except sqlite3.IntegrityError:

                    st.error(
                        "No se pudo registrar el socio."
                    )

    # ACTUALIZAR FECHA DE NACIMIENTO

    with st.expander("🎂 Actualizar fecha de nacimiento"):

        opciones = dict(zip(
            socios["nombre"] + " (ID " +
            socios["id"].astype(str) + ")",
            socios["id"]
        ))

        if opciones:

            with st.form("formulario_nacimiento"):

                seleccionado = st.selectbox(
                    "Seleccionar socio",
                    list(opciones.keys())
                )

                socio_id = int(
                    opciones[seleccionado]
                )

                fecha_actual = socios.loc[
                    socios["id"] == socio_id,
                    "fecha_nacimiento"
                ].iloc[0]

                if pd.notna(fecha_actual) and fecha_actual:

                    fecha_inicial = date.fromisoformat(
                        fecha_actual
                    )

                else:

                    fecha_inicial = date(2000, 1, 1)

                nueva_fecha = st.date_input(
                    "Fecha de nacimiento",
                    value=fecha_inicial,
                    min_value=date(1900, 1, 1),
                    max_value=HOY
                )

                actualizar = st.form_submit_button(
                    "Actualizar fecha"
                )

            if actualizar:

                with conectar() as con:

                    con.execute("""
                        UPDATE socios
                        SET fecha_nacimiento = ?
                        WHERE id = ?
                    """, (
                        nueva_fecha.isoformat(),
                        socio_id
                    ))

                st.success(
                    "Fecha de nacimiento actualizada."
                )

                st.rerun()

    st.divider()

    # BUSQUEDA Y FILTROS

    busqueda = st.text_input(
        "🔎 Buscar socio por nombre"
    )

    actividades = sorted(
        socios["actividad"].dropna().unique().tolist()
    )

    filtro_actividad = st.selectbox(
        "Filtrar por actividad",
        ["Todas"] + actividades
    )

    filtro_estado = st.selectbox(
        "Filtrar por estado",
        ["Todos", "Activo", "Inactivo"]
    )

    resultado = socios.copy()

    if busqueda:

        resultado = resultado[
            resultado["nombre"].str.contains(
                busqueda,
                case=False,
                regex=False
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

    st.write(
        f"Socios encontrados: {len(resultado)}"
    )

    st.dataframe(
        resultado[
            [
                "id",
                "nombre",
                "actividad",
                "estado",
                "fecha_nacimiento",
                "edad"
            ]
        ],
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "📥 Descargar padron CSV",
        resultado.to_csv(
            index=False
        ).encode("utf-8-sig"),
        file_name="socios_club.csv",
        mime="text/csv"
    )


# =====================================================
# 12. CONTROL DE CUOTAS
# =====================================================

elif pagina == "Cuotas":

    st.header("💰 Control de cuotas")

    st.caption(
        "Consulta de pagos, deudas y movimientos"
    )

    estado_filtro = st.selectbox(
        "Filtrar cuotas",
        [
            "Todas",
            "Vencida",
            "Pendiente",
            "Pagada"
        ]
    )

    resultado = cuotas.copy()

    if estado_filtro != "Todas":

        resultado = resultado[
            resultado["estado"] == estado_filtro
        ]

    st.dataframe(
        resultado[
            [
                "nombre",
                "actividad",
                "periodo",
                "importe",
                "estado",
                "dias_atraso"
            ]
        ],
        hide_index=True,
        use_container_width=True
    )

    st.divider()

    # REGISTRAR PAGOS

    st.subheader("Registrar un pago")

    disponibles = cuotas[
        cuotas["pendiente"]
    ].copy()

    if disponibles.empty:

        st.success(
            "Todas las cuotas estan pagadas."
        )

    else:

        disponibles["etiqueta"] = disponibles.apply(
            lambda fila: (
                f"{fila['nombre']} | "
                f"{fila['periodo']} | "
                f"{dinero(fila['importe'])}"
            ),
            axis=1
        )

        opciones = dict(zip(
            disponibles["etiqueta"],
            disponibles["id"]
        ))

        with st.form("formulario_pago"):

            seleccion = st.selectbox(
                "Seleccionar cuota pendiente",
                list(opciones.keys())
            )

            fecha_pago = st.date_input(
                "Fecha del pago",
                value=HOY,
                max_value=HOY
            )

            confirmar = st.form_submit_button(
                "Registrar pago"
            )

        if confirmar:

            cuota_id = int(
                opciones[seleccion]
            )

            importe = int(
                disponibles.loc[
                    disponibles["id"] == cuota_id,
                    "importe"
                ].iloc[0]
            )

            try:

                with conectar() as con:

                    con.execute("""
                        INSERT INTO pagos
                        (cuota_id, fecha, importe)
                        VALUES (?, ?, ?)
                    """, (
                        cuota_id,
                        fecha_pago.isoformat(),
                        importe
                    ))

                st.success(
                    "Pago registrado correctamente."
                )

                st.rerun()

            except sqlite3.IntegrityError:

                st.error(
                    "Esta cuota ya tiene un pago registrado."
                )

    st.divider()

    # HISTORIAL DE PAGOS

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
        historial.to_csv(
            index=False
        ).encode("utf-8-sig"),
        file_name="pagos_club.csv",
        mime="text/csv"
    )


# =====================================================
# 13. ACTIVIDADES DEPORTIVAS
# =====================================================

elif pagina == "Actividades":

    st.header("⚽ Actividades deportivas")

    st.caption(
        "Participacion y disponibilidad de cupos"
    )

    cupos = {
        "Futbol": 20,
        "Voley": 15,
        "Basquet": 15,
        "Natacion": 10
    }

    resumen = []

    for actividad, cupo in cupos.items():

        cantidad = len(
            activos[
                activos["actividad"] == actividad
            ]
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

    fig_actividades = px.bar(
        tabla,
        x="Actividad",
        y="Inscriptos",
        text="Inscriptos",
        color="Actividad",
        color_discrete_sequence=[
            "#344f91",
            "#6685c4",
            "#91a8d8",
            "#b9c9e9"
        ]
    )

    fig_actividades.update_layout(
        showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis_title="Actividad",
        yaxis_title="Cantidad de socios"
    )

    st.plotly_chart(
        fig_actividades,
        use_container_width=True
    )

    st.divider()

    actividad_elegida = st.selectbox(
        "Consultar inscriptos de",
        list(cupos.keys())
    )

    st.dataframe(
        activos[
            activos["actividad"] == actividad_elegida
        ][
            [
                "nombre",
                "actividad",
                "edad"
            ]
        ],
        hide_index=True,
        use_container_width=True
    )


# =====================================================
# 14. PIE DE PAGINA
# =====================================================

st.divider()

st.caption(
    "Grupo F | Tablero de gestion de socios, cuotas "
    "y actividades | Proyecto educativo"
)

