# 🩵 Tablero Administrativo — Club Atlético Albiceleste

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://tablero-club-ykbxorc4szqemuolvpqpbf.streamlit.app/)

**Aplicación en vivo:** https://tablero-club-ykbxorc4szqemuolvpqpbf.streamlit.app/

Sistema de gestión administrativa desarrollado con Python y Streamlit para organizar el padrón de socios, controlar cuotas y vencimientos, consultar cupos por actividad deportiva y exportar reportes en CSV y Excel.

> **Nota académica:** Proyecto educativo desarrollado con fines de portfolio y demostración utilizando datos ficticios. No posee vínculo oficial con instituciones deportivas reales.

## 📸 Capturas de pantalla

* **Resumen general:**
 ![Resumen general](resumen.png)
* **Distribución de edades:**
 ![Distribución de edades](edades.png)
* **Socios activos por actividad y Estado de cuotas:**
![Estado de cuotas](graficos.png)

## 🎯 Objetivo del proyecto

Facilitar el seguimiento administrativo de un club mediante una interfaz visual clara que permita registrar socios, controlar pagos y cuotas vencidas, analizar la composición etaria y la participación deportiva, y descargar información consolidada.

## ⚙️ Funcionalidades

### 1. Inicio y resumen general
- Indicadores principales: total de socios, socios activos e inactivos, cuotas pendientes y vencidas, recaudación mensual y deuda total.
- Cumpleaños del mes con cálculo de edad y formato en español.
- Gráficos interactivos con Plotly: socios activos por actividad, estado de cuotas, distribución por rangos de edad y evolución de ingresos.
- Listado de deudas vencidas con días de atraso.

### 2. Gestión de socios
- Alta de nuevos socios con nombre, actividad deportiva, fecha de nacimiento y estado (`Activo` / `Inactivo`).
- Actualización de fecha de nacimiento y cálculo automático de edad.
- Búsqueda por nombre y filtros por actividad y estado.
- Exportación del padrón a CSV.

### 3. Control de cuotas y pagos
- Consulta de cuotas filtradas por estado (`Pagada`, `Pendiente`, `Vencida`) y días de atraso.
- Generación de cuotas mensuales para socios activos.
- Registro de pagos con validación de duplicados en base de datos y actualización del historial de pagos.
- Descarga del historial de pagos en CSV.

### 4. Actividades deportivas y reportes
- Tabla y gráfico de inscriptos, cupos máximos y lugares disponibles por actividad (`Fútbol`, `Voley`, `Básquet`, `Natación`).
- Exportación consolidada de socios, cuotas y pagos a Excel (`.xlsx`).

## 🛠️ Tecnologías utilizadas

- **Python** (versión de referencia: Python 3.11+)
- **Streamlit** — interfaz web interactiva
- **Pandas** — procesamiento, filtros y agregaciones tabulares
- **Plotly Express** — gráficos interactivos
- **SQLite** — persistencia local de socios, cuotas y pagos
- **openpyxl** — generación de archivos Excel (`.xlsx`)
- **pytest** — pruebas unitarias de funciones de cálculo y reglas de negocio

## 📁 Estructura del proyecto

```text
tablero-club/
├── app.py
├── tests/
│   └── test_calculos.py
├── .gitignore
├── requirements.txt
└── README.md


## 👥 Equipo y aportes

Proyecto académico realizado en equipo (sin vínculo oficial con clubes reales):

* **Celeste Aguilera**
* **Amalia Decima**
* **Brisa Galarza**
* **Micaela Saavedra**

