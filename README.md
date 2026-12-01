
# 📊 Tablero de Gestión de Club

Sistema de gestión administrativa desarrollado con Python y Streamlit para organizar la información de socios, cuotas y actividades deportivas de un club.

## 🎯 Objetivo del proyecto

El objetivo es facilitar el seguimiento de los socios, controlar los pagos de cuotas y visualizar información estadística que permita mejorar la toma de decisiones dentro de la institución.

## ⚙️ Funcionalidades

### 1. Resumen general
- Cantidad de socios activos.
- Cuotas vencidas.
- Recaudación mensual.
- Deuda pendiente.
- Edad promedio de los socios.
- Gráficos estadísticos.

### 2. Gestión de socios
- Registro de nuevos socios.
- Nombre y apellido.
- Actividad deportiva.
- Estado del socio.
- Fecha de nacimiento.
- Cálculo automático de edad.
- Búsqueda y filtros.
- Exportación del padrón a CSV.

### 3. Estadísticas de edades
- Distribución de socios por rangos de edad.
- Cantidad de socios por grupo etario.
- Distribución porcentual.
- Edad promedio.

### 4. Control de cuotas
- Consulta de cuotas.
- Identificación de pagos pendientes.
- Detección de cuotas vencidas.
- Registro de pagos.
- Historial de pagos.
- Exportación de información.

### 5. Actividades deportivas
- Cantidad de inscriptos por actividad.
- Control de cupos.
- Cantidad de lugares disponibles.
- Gráficos comparativos.

## 🛠️ Tecnologías utilizadas

- Python
- Streamlit
- Pandas
- SQLite

## 📁 Estructura del proyecto

```text
tablero-club/
│
├── app.py
├── requirements.txt
└── README.md
```

## 🚀 Instalación

Instalar las dependencias:

```bash
pip install -r requirements.txt
```

Ejecutar la aplicación:

```bash
streamlit run app.py
```

## 📈 Importancia de los datos estadísticos

La incorporación de fechas de nacimiento permite analizar la composición etaria de los socios.

Esta información puede utilizarse para identificar los grupos de edad predominantes y planificar actividades, recursos e instalaciones de acuerdo con las necesidades de los integrantes del club.

Los gráficos de actividades y cuotas también permiten analizar la participación deportiva y la situación financiera de la institución.

## 👥 Proyecto académico

Desarrollado por Grupo F.

Proyecto educativo de gestión y análisis de datos.

