
import streamlit as st
import pandas as pd
import sqlite3
from datetime import date, timedelta
from pathlib import Path

# =====================================================
# 1. CONFIGURACION
# =====================================================

st.set_page_config(
    page_title="Tablero Administrativo",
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
# 2. CONEXION A BASE DE DATOS
# =====================================================

def conectar():
    return sqlite3.connect(BASE)


def calcular_edad(fecha_nacimiento):
    if not fecha_nacimiento:
        return None

    nacimiento = date.fromisoformat(str(fecha_nacimiento))

    edad = HOY.year - nacimiento.year

    if (HOY.month, HOY.day) < (
        nacimiento.month, nacimiento.day
    ):
        edad -= 1

    return edad


# =====================================================
# 3. SOCIOS DE DEMOSTRACION
# =====================================================

socios_demo = [
    ("Martina Lopez", "Voley", "2002-05-12"),
    ("Juan Perez", "Futbol", "1995-08-20"),
    ("Lucia Fernandez", "Basquet", "1988-03-15"),
    ("Tomas Gomez", "Futbol", "2005-11-09"),
    ("Camila Ruiz", "Voley", "1999-06-24"),
    ("Nicolas Diaz", "Basquet", "1978-01-30"),
    ("Sofia Martinez", "Natacion", "1960-09-18"),
    ("Mateo Garcia", "Futbol", "2001-04-07"),
    ("Valentina Torres", "Natacion", "1992-12-02"),
    ("Bruno Romero", "Voley", "1985-07-14"),
    ("Agustina Silva", "Futbol", "2004-02-11"),
    ("Facundo Castro", "Basquet", "1990-06-19"),
    ("Julieta Molina", "Voley", "1998-10-25"),
    ("Santiago Herrera", "Futbol", "1972-03-08"),
    ("Florencia Rojas", "Natacion", "2007-07-16"),
    ("Lucas Medina", "Basquet", "1982-12-05"),
    ("Micaela Acosta", "Voley", "1965-04-21"),
    ("Benjamin Ortiz", "Futbol", "2010-09-13"),
    ("Carolina Vega", "Natacion", "1975-01-27"),
    ("Franco Benitez", "Basquet", "1993-11-30"),
]


# =====================================================
# 4. CREACION Y ACTUALIZACION DE LA BASE
# =====================================================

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

        # Agregar fecha de nacimiento a bases anteriores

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

        # Insertar los 20 socios sin duplicar nombres.
        # Si ya existen, completar su fecha solo si falta.

        for nombre, actividad, nacimiento in socios_demo:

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
                    VALUES (?, ?, 'Activo', ?)
                """, (
                    nombre,
                    actividad,
                    nacimiento
                ))

                socio_id = cursor.lastrowid

            # Crear cuota del mes si no existe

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

        # Crear algunas cuotas anteriores de demostracion

        vencimiento_anterior = (
            date.fromisoformat(MES_ANTERIOR + "-01")
            + timedelta(days=9)
        ).isoformat()

        for nombre, actividad, nacimiento in socios_demo[:3]:

            socio_id = con.execute("""
                SELECT id FROM socios WHERE nombre = ?
            """, (nombre,)).fetchone()[0]

            con.execute("""
                INSERT OR IGNORE INTO cuotas
                (socio_id, periodo, importe, vencimiento)
                VALUES (?, ?, ?, ?)
            """, (
                socio_id,
                MES_ANTERIOR,
                CUOTA,
                vencimiento_anterior
            ))

        # Registrar algunos pagos de demostracion

        for nombre, actividad, nacimiento in socios_demo[:10]:

            socio_id = con.execute("""
                SELECT id FROM socios WHERE nombre = ?
            """, (nombre,)).fetchone()[0]

            cuota = con.execute("""
                SELECT id FROM cuotas
                WHERE socio_id = ? AND periodo = ?
            """, (socio_id, MES)).fetchone()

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
# 5. FUNCIONES DE CONSULTA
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
# 6. CARGAR SOCIOS Y EDADES
# =====================================================

socios = consultar("""
    SELECT * FROM socios
    ORDER BY nombre
""")

socios["edad"] = socios["fecha_nacimiento"].apply(
    calcular_edad
)


# =====================================================
# 7. CARGAR CUOTAS Y PAGOS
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
    cuotas["vencimiento"]
).dt.date

cuotas["vencida"] = (
    cuotas["pendiente"]
    & (cuotas["vencimiento_fecha"] < HOY)
)

cuotas["dias_atraso"] = cuotas["vencimiento_fecha"].apply(
    lambda d: max((HOY - d).days, 0)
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
# 8. ESTADISTICAS GENERALES
# =====================================================

activos = socios[
    socios["estado"] == "Activo"
]

socios_activos = len(activos)

socios_con_edad = socios.dropna(
    subset=["edad"]
).copy()

edad_promedio = (
    round(socios_con_edad["edad"].mean(), 1)
    if not socios_con_edad.empty
    else 0
)

cuotas_vencidas = int(
    cuotas["vencida"].sum()
)

pagos_mes = cuotas[
    cuotas["fecha_pago"].fillna("").str.startswith(MES)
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


# =====================================================
# 9. ESTILO VISUAL
# =====================================================

st.markdown("""
<style>

.stApp {
    background-color: #fff9fb;
}

h1, h2, h3 {
    color: #781c45;
}

div[data-testid="stMetric"] {
    background: #ffffff;
    border: 1px solid #f1d5e0;
    border-radius: 14px;
    padding: 16px;
}

section[data-testid="stSidebar"] {
    background-color: #f7e8ee;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# 10. MENU
# =====================================================

st.sidebar.title("Gestion Administrativa")
st.sidebar.caption("Proyecto Grupo F")
st.sidebar.caption("Prototipo con datos ficticios")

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
    "Socios, cuotas y actividades en una sola pantalla"
)

st.info(
    "Demostracion educativa con datos ficticios."
)


# =====================================================
# 11. RESUMEN GENERAL
# =====================================================

if pagina == "Resumen general":

    st.header("📊 Resumen general")

    a, b, c, d, e = st.columns(5)

    a.metric("Socios activos", socios_activos)

    b.metric(
        "Cuotas vencidas",
        cuotas_vencidas
    )

    c.metric(
        "Recaudado este mes",
        dinero(recaudacion)
    )

    d.metric(
        "Deuda pendiente",
        dinero(deuda_total)
    )

    e.metric(
        "Edad promedio",
        f"{edad_promedio} años"
    )

    st.divider()

    izquierda, derecha = st.columns(2)

    with izquierda:

        st.subheader("Socios por actividad")

        conteo = activos["actividad"].value_counts()

        st.bar_chart(conteo)

    with derecha:

        st.subheader("Estado de las cuotas")

        estados = cuotas["estado"].value_counts()

        st.bar_chart(estados)

    # ESTADISTICAS DE EDADES

    st.divider()

    st.header("📈 Estadisticas de edades")

    if socios_con_edad.empty:

        st.warning(
            "No hay fechas de nacimiento cargadas."
        )

    else:

        rangos = [
            0, 17, 25, 35, 45, 60, 120
        ]

        etiquetas = [
            "0-17 años",
            "18-25 años",
            "26-35 años",
            "36-45 años",
            "46-60 años",
            "Mas de 60 años"
        ]

        socios_con_edad["rango_edad"] = pd.cut(
            socios_con_edad["edad"],
            bins=rangos,
            labels=etiquetas,
            include_lowest=True
        )

        conteo_edades = (
            socios_con_edad["rango_edad"]
            .value_counts()
            .reindex(etiquetas, fill_value=0)
        )

        izquierda, derecha = st.columns(2)

        with izquierda:

            st.subheader("Cantidad de socios por edad")

            st.bar_chart(conteo_edades)

        with derecha:

            st.subheader("Distribucion porcentual")

            porcentajes = (
                conteo_edades
                / conteo_edades.sum()
                * 100
            )

            st.bar_chart(porcentajes)

        st.metric(
            "Socios con fecha de nacimiento",
            len(socios_con_edad)
        )

        st.metric(
            "Edad promedio de los socios",
            f"{edad_promedio} años"
        )

        st.subheader("Detalle de edades")

        st.dataframe(
            socios_con_edad[
                ["nombre", "fecha_nacimiento", "edad"]
            ],
            hide_index=True,
            use_container_width=True
        )

    # DEUDAS VENCIDAS

    st.divider()

    st.subheader("Deudas vencidas")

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
# 12. SOCIOS
# =====================================================

elif pagina == "Socios":

    st.header("👥 Padron de socios")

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

            guardar = st.form_submit_button(
                "Guardar socio"
            )

        if guardar:

            if not nombre_nuevo.strip():

                st.error(
                    "Debes ingresar el nombre."
                )

            else:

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
                            HOY.replace(day=1)
                            + timedelta(days=9)
                        ).isoformat()

                        con.execute("""
                            INSERT OR IGNORE INTO cuotas
                            (socio_id, periodo, importe, vencimiento)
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

    # ACTUALIZAR FECHA

    with st.expander("🎂 Actualizar fecha de nacimiento"):

        opciones = dict(zip(
            socios["nombre"] + " (ID " +
            socios["id"].astype(str) + ")",
            socios["id"]
        ))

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

        with st.form("actualizar_nacimiento"):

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
                "Fecha actualizada correctamente."
            )

            st.rerun()

    st.divider()

    # FILTROS

    busqueda = st.text_input(
        "Buscar socio por nombre"
    )

    actividades = sorted(
        socios["actividad"].unique().tolist()
    )

    filtro_actividad = st.selectbox(
        "Filtrar por actividad",
        ["Todas"] + actividades
    )

    filtro_estado = st.selectbox(
        "Estado del socio",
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
        resultado,
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "Descargar padron CSV",
        resultado.to_csv(
            index=False
        ).encode("utf-8-sig"),
        file_name="socios_club.csv",
        mime="text/csv"
    )


# =====================================================
# 13. CUOTAS
# =====================================================

elif pagina == "Cuotas":

    st.header("💰 Control de cuotas")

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
            lambda f: (
                f"{f['nombre']} | {f['periodo']} | "
                f"{dinero(f['importe'])}"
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
                    "Esta cuota ya tiene un pago."
                )

    st.divider()

    st.subheader("Historial de pagos")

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
        "Descargar historial CSV",
        historial.to_csv(
            index=False
        ).encode("utf-8-sig"),
        file_name="pagos_club.csv",
        mime="text/csv"
    )


# =====================================================
# 14. ACTIVIDADES
# =====================================================

elif pagina == "Actividades":

    st.header("⚽ Actividades deportivas")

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

    st.subheader("Inscriptos por deporte")

    st.bar_chart(
        tabla.set_index("Actividad")[
            ["Inscriptos", "Cupo"]
        ]
    )

    actividad_elegida = st.selectbox(
        "Ver inscriptos de",
        list(cupos.keys())
    )

    st.dataframe(
        activos[
            activos["actividad"] == actividad_elegida
        ][["nombre", "actividad", "edad"]],
        hide_index=True,
        use_container_width=True
    )


# =====================================================
# 15. PIE DE PAGINA
# =====================================================

st.divider()

st.caption(
    "Grupo F | Tablero de gestion de socios, cuotas "
    "y actividades | Datos ficticios de demostracion"
)
