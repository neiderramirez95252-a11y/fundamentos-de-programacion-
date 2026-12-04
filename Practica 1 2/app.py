import os
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Dashboard Matrículas - Univ. Colegio Mayor de Cundinamarca",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

COLOR_BG_DARK = "#0B132B"
COLOR_SIDEBAR = "#1C2541"
COLOR_SECONDARY = "#3A506B"
COLOR_ACCENT = "#5BC0BE"
PALETTE = [COLOR_ACCENT, COLOR_SECONDARY, "#6FFFE9", "#4EA8DE", "#7400B8"]

st.markdown(
    f"""
    <style>
        .stApp {{
            background-color: {COLOR_BG_DARK};
            color: #FFFFFF;
        }}
        [data-testid="stSidebar"] {{
            background-color: {COLOR_SIDEBAR};
            border-right: 1px solid {COLOR_SECONDARY};
        }}
        [data-testid="stSidebar"] * {{
            color: #FFFFFF !important;
        }}
        h1, h2, h3 {{
            color: {COLOR_ACCENT} !important;
        }}
        .stTabs [data-baseweb="tab-list"] {{
            gap: 10px;
            background-color: {COLOR_SIDEBAR};
            padding: 8px;
            border-radius: 10px;
        }}
        .stTabs [data-baseweb="tab"] {{
            background-color: transparent;
            color: #FFFFFF;
            border-radius: 6px;
            padding: 8px 16px;
        }}
        .stTabs [aria-selected="true"] {{
            background-color: {COLOR_ACCENT} !important;
            color: {COLOR_BG_DARK} !important;
            font-weight: bold;
        }}
        .review-box {{
            background-color: {COLOR_SIDEBAR};
            border-left: 5px solid {COLOR_ACCENT};
            padding: 15px 20px;
            border-radius: 0px 8px 8px 0px;
            margin-top: 15px;
            color: #E0E1DD;
            font-size: 15px;
            line-height: 1.5;
        }}
        .streamlit-expanderHeader {{
            background-color: {COLOR_SIDEBAR} !important;
            color: {COLOR_ACCENT} !important;
            border-radius: 8px;
            font-weight: bold;
        }}
    </style>
""",
    unsafe_allow_html=True,
)


@st.cache_data
def cargar_datos():
    ruta = os.path.join(
        "database",
        "Valor_de_Matricula_-_Programas_Universidad_Colegio_Mayor_de_Cundinamarca_20261126.csv",
    )
    df = pd.read_csv(ruta, dtype=str)
    df.columns = df.columns.str.strip()

    for col in [
        "PROGRAMA",
        "NIVEL DE INGRESOS",
        "NIVEL DE INGRESO MAXIMO",
    ]:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()
            df.loc[
                df[col].isin(["", "nan", "None", "NaN"]), col
            ] = pd.NA

    for col in ["VALOR DE MATRICULA", "Valor en SMLMV"]:
        if col in df.columns:
            limpio = (
                df[col]
                .astype(str)
                .str.replace("$", "", regex=False)
                .str.replace("COP", "", regex=False)
                .str.replace("\xa0", "", regex=False)
                .str.strip()
            )
            limpio = limpio.str.replace(".", "", regex=False).str.replace(
                ",", ".", regex=False
            )
            df[col] = pd.to_numeric(limpio, errors="coerce")

    return df


try:
    df_raw = cargar_datos()
except FileNotFoundError:
    st.error(
        "⚠️ No se encontró el archivo en la ruta: `database\\Valor_de_Matricula_-_Programas_Universidad_Colegio_Mayor_de_Cundinamarca_20261126.csv`."
    )
    st.stop()

st.sidebar.title("🎛️ Filtros Encadenados")
st.sidebar.markdown(
    "Selecciona en orden; cada filtro actualiza las opciones disponibles del siguiente."
)

df_filtrado = df_raw.copy()

opciones_prog = sorted(df_filtrado["PROGRAMA"].dropna().unique())
sel_prog = st.sidebar.multiselect("1. PROGRAMA", opciones_prog)
if sel_prog:
    df_filtrado = df_filtrado[df_filtrado["PROGRAMA"].isin(sel_prog)]

opciones_niv_ing = sorted(df_filtrado["NIVEL DE INGRESOS"].dropna().unique())
sel_niv_ing = st.sidebar.multiselect("2. NIVEL DE INGRESOS", opciones_niv_ing)
if sel_niv_ing:
    df_filtrado = df_filtrado[
        df_filtrado["NIVEL DE INGRESOS"].isin(sel_niv_ing)
    ]

opciones_niv_max = sorted(
    df_filtrado["NIVEL DE INGRESO MAXIMO"].dropna().unique()
)
sel_niv_max = st.sidebar.multiselect(
    "3. NIVEL DE INGRESO MAXIMO", opciones_niv_max
)
if sel_niv_max:
    df_filtrado = df_filtrado[
        df_filtrado["NIVEL DE INGRESO MAXIMO"].isin(sel_niv_max)
    ]

opciones_val_mat = sorted(df_filtrado["VALOR DE MATRICULA"].dropna().unique())
sel_val_mat = st.sidebar.multiselect("4. VALOR DE MATRICULA", opciones_val_mat)
if sel_val_mat:
    df_filtrado = df_filtrado[
        df_filtrado["VALOR DE MATRICULA"].isin(sel_val_mat)
    ]

opciones_smlmv = sorted(df_filtrado["Valor en SMLMV"].dropna().unique())
sel_smlmv = st.sidebar.multiselect("5. Valor en SMLMV", opciones_smlmv)
if sel_smlmv:
    df_filtrado = df_filtrado[df_filtrado["Valor en SMLMV"].isin(sel_smlmv)]

st.title("📊 Análisis de Valores de Matrícula")
st.markdown(
    "**Universidad Colegio Mayor de Cundinamarca** | Panel interactivo de costos y niveles socioeconómicos"
)

prom_mat = (
    df_filtrado["VALOR DE MATRICULA"].mean()
    if not df_filtrado.empty
    else 0
)
prom_smlmv = (
    df_filtrado["Valor en SMLMV"].mean() if not df_filtrado.empty else 0
)

col_m1, col_m2, col_m3 = st.columns(3)
col_m1.metric("Registros Filtrados", f"{len(df_filtrado):,}")
col_m2.metric(
    "Promedio Matrícula",
    f"${prom_mat:,.0f}" if pd.notna(prom_mat) else "$0",
)
col_m3.metric(
    "Promedio SMLMV", f"{prom_smlmv:.2f}" if pd.notna(prom_smlmv) else "0.00"
)

st.markdown("---")

with st.expander(
    "📂 Ver / Ocultar Tabla de Datos Filtrados (Clic para desplegar)",
    expanded=False,
):
    st.dataframe(df_filtrado, use_container_width=True, height=350)


def estilizar_figura(fig, titulo):
    fig.update_layout(
        title=dict(
            text=titulo, font=dict(size=20, color=COLOR_ACCENT), x=0.02
        ),
        paper_bgcolor=COLOR_SIDEBAR,
        plot_bgcolor=COLOR_BG_DARK,
        font=dict(color="#FFFFFF"),
        xaxis=dict(gridcolor=COLOR_SECONDARY, zerolinecolor=COLOR_SECONDARY),
        yaxis=dict(gridcolor=COLOR_SECONDARY, zerolinecolor=COLOR_SECONDARY),
        margin=dict(l=40, r=40, t=60, b=40),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    return fig


tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📚 PROGRAMA",
    "💰 NIVEL DE INGRESOS",
    "📈 NIVEL DE INGRESO MAXIMO",
    "💵 VALOR DE MATRICULA",
    "⚖️ Valor en SMLMV",
])

with tab1:
    df_prog = (
        df_filtrado.groupby("PROGRAMA", as_index=False)["VALOR DE MATRICULA"]
        .mean()
        .sort_values(by="VALOR DE MATRICULA", ascending=True)
    )
    fig1 = px.bar(
        df_prog,
        x="VALOR DE MATRICULA",
        y="PROGRAMA",
        orientation="h",
        color_discrete_sequence=[COLOR_ACCENT],
        labels={
            "VALOR DE MATRICULA": "Valor Promedio ($ COP)",
            "PROGRAMA": "Programa Académico",
        },
    )
    fig1.update_traces(marker_line_color=COLOR_SECONDARY, marker_line_width=1.5)
    st.plotly_chart(
        estilizar_figura(fig1, "Valor Promedio de Matrícula por Programa"),
        use_container_width=True,
    )
    st.markdown(
        """
    <div class="review-box">
        <strong>📌 Reseña - Categoría Programa:</strong><br>
        Esta visualización compara la inversión económica promedio requerida por cada carrera profesional o tecnológica. 
        Permite identificar rápidamente qué programas concentran los costos más elevados y cómo se distribuye la oferta académica frente a los aranceles institucionales.
    </div>
    """,
        unsafe_allow_html=True,
    )

with tab2:
    df_ing = df_filtrado["NIVEL DE INGRESOS"].value_counts().reset_index()
    df_ing.columns = ["NIVEL DE INGRESOS", "Cantidad"]
    fig2 = px.pie(
        df_ing,
        names="NIVEL DE INGRESOS",
        values="Cantidad",
        hole=0.45,
        color_discrete_sequence=PALETTE,
    )
    fig2.update_traces(
        textposition="inside",
        textinfo="percent+label",
        marker=dict(line=dict(color=COLOR_BG_DARK, width=2)),
    )
    st.plotly_chart(
        estilizar_figura(
            fig2, "Distribución Proporcional por Nivel de Ingresos"
        ),
        use_container_width=True,
    )
    st.markdown(
        """
    <div class="review-box">
        <strong>📌 Reseña - Categoría Nivel de Ingresos:</strong><br>
        El nivel de ingresos determina la estratificación socioeconómica del núcleo familiar del estudiante. 
        Este gráfico evidencia el peso porcentual de cada rango de ingresos dentro de la estructura tarifaria, reflejando el enfoque de equidad y acceso a la educación superior.
    </div>
    """,
        unsafe_allow_html=True,
    )

with tab3:
    df_max = (
        df_filtrado.groupby("NIVEL DE INGRESO MAXIMO", as_index=False)[
            "VALOR DE MATRICULA"
        ]
        .mean()
        .sort_values(by="VALOR DE MATRICULA")
    )
    fig3 = px.bar(
        df_max,
        x="NIVEL DE INGRESO MAXIMO",
        y="VALOR DE MATRICULA",
        color_discrete_sequence=[COLOR_SECONDARY],
        labels={
            "VALOR DE MATRICULA": "Matrícula Promedio ($ COP)",
            "NIVEL DE INGRESO MAXIMO": "Tope de Ingreso",
        },
    )
    fig3.update_traces(
        marker_color=COLOR_ACCENT,
        marker_line_color="#FFFFFF",
        marker_line_width=1,
    )
    st.plotly_chart(
        estilizar_figura(
            fig3, "Relación entre Nivel de Ingreso Máximo y Costo de Matrícula"
        ),
        use_container_width=True,
    )
    st.markdown(
        """
    <div class="review-box">
        <strong>📌 Reseña - Categoría Nivel de Ingreso Máximo:</strong><br>
        Representa el techo o límite superior de ingresos evaluado para asignar la tarifa correspondiente. 
        A medida que el tope de ingreso máximo aumenta, se observa el escalonamiento progresivo en el valor liquidado de la matrícula.
    </div>
    """,
        unsafe_allow_html=True,
    )

with tab4:
    fig4 = px.histogram(
        df_filtrado,
        x="VALOR DE MATRICULA",
        nbins=20,
        color_discrete_sequence=[COLOR_ACCENT],
        labels={"VALOR DE MATRICULA": "Valor de Matrícula ($ COP)"},
    )
    fig4.update_layout(yaxis_title="Frecuencia de Registros", bargap=0.1)
    st.plotly_chart(
        estilizar_figura(
            fig4, "Distribución de Frecuencia de los Valores de Matrícula"
        ),
        use_container_width=True,
    )
    st.markdown(
        """
    <div class="review-box">
        <strong>📌 Reseña - Categoría Valor de Matrícula:</strong><br>
        El histograma muestra la concentración de las tarifas en pesos colombianos. Permite detectar los rangos de precios más comunes (moda) 
        y evaluar la dispersión entre las matrículas subsidiadas de bajo costo y las tarifas plenas.
    </div>
    """,
        unsafe_allow_html=True,
    )

with tab5:
    fig5 = px.box(
        df_filtrado,
        x="PROGRAMA",
        y="Valor en SMLMV",
        color_discrete_sequence=[COLOR_ACCENT],
        labels={
            "Valor en SMLMV": "Salarios Mínimos (SMLMV)",
            "PROGRAMA": "Programa",
        },
    )
    fig5.update_traces(
        fillcolor=COLOR_SECONDARY, line=dict(color=COLOR_ACCENT, width=2)
    )
    st.plotly_chart(
        estilizar_figura(
            fig5, "Dispersión del Valor en SMLMV por Programa Académico"
        ),
        use_container_width=True,
    )
    st.markdown(
        """
    <div class="review-box">
        <strong>📌 Reseña - Categoría Valor en SMLMV:</strong><br>
        Expresar la matrícula en Salarios Mínimos Legales Mensuales Vigentes (SMLMV) estandariza el costo real en el tiempo frente a la inflación. 
        Este diagrama de caja revela la mediana, los cuartiles y la amplitud de cobro en salarios mínimos para cada programa.
    </div>
    """,
        unsafe_allow_html=True,
    )

    import os
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Dashboard Matrículas - Univ. Colegio Mayor de Cundinamarca",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

COLOR_BG_DARK = "#0B132B"
COLOR_SIDEBAR = "#1C2541"
COLOR_SECONDARY = "#3A506B"
COLOR_ACCENT = "#5BC0BE"
PALETTE = [
    COLOR_ACCENT,
    COLOR_SECONDARY,
    "#6FFFE9",
    "#4EA8DE",
    "#90E0EF",
    "#48CAE4",
    "#00B4D8",
    "#0077B6",
]

st.markdown(
    f"""
    <style>
        .stApp {{
            background-color: {COLOR_BG_DARK};
            color: #FFFFFF;
        }}
        [data-testid="stSidebar"] {{
            background-color: {COLOR_SIDEBAR};
            border-right: 1px solid {COLOR_SECONDARY};
        }}
        [data-testid="stSidebar"] * {{
            color: #FFFFFF !important;
        }}
        h1, h2, h3 {{
            color: {COLOR_ACCENT} !important;
        }}
        .stTabs [data-baseweb="tab-list"] {{
            gap: 8px;
            background-color: {COLOR_SIDEBAR};
            padding: 8px;
            border-radius: 10px;
            flex-wrap: wrap;
        }}
        .stTabs [data-baseweb="tab"] {{
            background-color: transparent;
            color: #FFFFFF;
            border-radius: 6px;
            padding: 8px 14px;
        }}
        .stTabs [aria-selected="true"] {{
            background-color: {COLOR_ACCENT} !important;
            color: {COLOR_BG_DARK} !important;
            font-weight: bold;
        }}
        .review-box {{
            background-color: {COLOR_SIDEBAR};
            border-left: 5px solid {COLOR_ACCENT};
            padding: 15px 20px;
            border-radius: 0px 8px 8px 0px;
            margin-top: 15px;
            color: #E0E1DD;
            font-size: 15px;
            line-height: 1.5;
        }}
        .streamlit-expanderHeader {{
            background-color: {COLOR_SIDEBAR} !important;
            color: {COLOR_ACCENT} !important;
            border-radius: 8px;
            font-weight: bold;
        }}
    </style>
""",
    unsafe_allow_html=True,
)


def limpiar_numero_colombia(serie):
    s = (
        serie.astype(str)
        .str.replace("$", "", regex=False)
        .str.replace("COP", "", regex=False)
        .str.replace("\xa0", "", regex=False)
        .str.strip()
    )
    # Caso 1: tiene punto y coma (ej: 1.500.000,50 -> quitamos puntos, cambiamos coma por punto)
    ambos = s.str.contains(r"\.", regex=True) & s.str.contains(",", regex=False)
    s = s.where(
        ~ambos,
        s.str.replace(".", "", regex=False).str.replace(",", ".", regex=False),
    )
    # Caso 2: solo tiene coma (ej: 2,5 -> cambiamos coma por punto)
    solo_coma = ~s.str.contains(r"\.", regex=True) & s.str.contains(
        ",", regex=False
    )
    s = s.where(~solo_coma, s.str.replace(",", ".", regex=False))
    # Caso 3: solo tiene puntos y varios grupos de 3 dígitos (ej: 1.500.000 -> quitamos puntos)
    miles_punto = s.str.match(r"^\d{1,3}(\.\d{3})+$")
    s = s.where(~miles_punto, s.str.replace(".", "", regex=False))
    return pd.to_numeric(s, errors="coerce")


@st.cache_data
def cargar_datos():
    ruta = os.path.join(
        "database",
        "Valor_de_Matricula_-_Programas_Universidad_Colegio_Mayor_de_Cundinamarca_20261126.csv",
    )
    df = pd.read_csv(ruta, dtype=str)
    df.columns = df.columns.str.strip()

    for col in [
        "PROGRAMA",
        "NIVEL DE INGRESOS",
        "NIVEL DE INGRESO MAXIMO",
    ]:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()
            df.loc[
                df[col].isin(["", "nan", "None", "NaN"]), col
            ] = pd.NA

    for col in ["VALOR DE MATRICULA", "Valor en SMLMV"]:
        if col in df.columns:
            df[col] = limpiar_numero_colombia(df[col])

    return df


try:
    df_raw = cargar_datos()
except FileNotFoundError:
    st.error(
        "⚠️ No se encontró el archivo en la ruta: `database\\Valor_de_Matricula_-_Programas_Universidad_Colegio_Mayor_de_Cundinamarca_20261126.csv`."
    )
    st.stop()

# FILTROS ENCADENADOS EN EL PANEL IZQUIERDO
st.sidebar.title("🎛️ Filtros Encadenados")
st.sidebar.markdown(
    "Selecciona en orden; cada filtro actualiza las opciones disponibles del siguiente."
)

df_filtrado = df_raw.copy()

opciones_prog = sorted(df_filtrado["PROGRAMA"].dropna().unique())
sel_prog = st.sidebar.multiselect("1. PROGRAMA", opciones_prog)
if sel_prog:
    df_filtrado = df_filtrado[df_filtrado["PROGRAMA"].isin(sel_prog)]

opciones_niv_ing = sorted(df_filtrado["NIVEL DE INGRESOS"].dropna().unique())
sel_niv_ing = st.sidebar.multiselect("2. NIVEL DE INGRESOS", opciones_niv_ing)
if sel_niv_ing:
    df_filtrado = df_filtrado[
        df_filtrado["NIVEL DE INGRESOS"].isin(sel_niv_ing)
    ]

opciones_niv_max = sorted(
    df_filtrado["NIVEL DE INGRESO MAXIMO"].dropna().unique()
)
sel_niv_max = st.sidebar.multiselect(
    "3. NIVEL DE INGRESO MAXIMO", opciones_niv_max
)
if sel_niv_max:
    df_filtrado = df_filtrado[
        df_filtrado["NIVEL DE INGRESO MAXIMO"].isin(sel_niv_max)
    ]

opciones_val_mat = sorted(df_filtrado["VALOR DE MATRICULA"].dropna().unique())
sel_val_mat = st.sidebar.multiselect("4. VALOR DE MATRICULA", opciones_val_mat)
if sel_val_mat:
    df_filtrado = df_filtrado[
        df_filtrado["VALOR DE MATRICULA"].isin(sel_val_mat)
    ]

opciones_smlmv = sorted(df_filtrado["Valor en SMLMV"].dropna().unique())
sel_smlmv = st.sidebar.multiselect("5. Valor en SMLMV", opciones_smlmv)
if sel_smlmv:
    df_filtrado = df_filtrado[df_filtrado["Valor en SMLMV"].isin(sel_smlmv)]

# ENCABEZADO Y MÉTRICAS
st.title("📊 Análisis de Valores de Matrícula")
st.markdown(
    "**Universidad Colegio Mayor de Cundinamarca** | Análisis por grupos de categorías"
)

prom_mat = (
    df_filtrado["VALOR DE MATRICULA"].mean()
    if not df_filtrado.empty
    else 0
)
prom_smlmv = (
    df_filtrado["Valor en SMLMV"].mean() if not df_filtrado.empty else 0
)

col_m1, col_m2, col_m3 = st.columns(3)
col_m1.metric("Registros Filtrados", f"{len(df_filtrado):,}")
col_m2.metric(
    "Promedio Matrícula",
    f"${prom_mat:,.0f}" if pd.notna(prom_mat) else "$0",
)
col_m3.metric(
    "Promedio SMLMV", f"{prom_smlmv:.2f}" if pd.notna(prom_smlmv) else "0.00"
)

st.markdown("---")

# ÚNICA TABLA OCULTA POR DEFECTO
with st.expander(
    "📂 Ver / Ocultar Tabla de Datos Filtrados (Clic para desplegar)",
    expanded=False,
):
    st.dataframe(df_filtrado, use_container_width=True, height=350)


def estilizar_figura(fig, titulo, alto=500):
    fig.update_layout(
        title=dict(
            text=titulo, font=dict(size=20, color=COLOR_ACCENT), x=0.02
        ),
        paper_bgcolor=COLOR_SIDEBAR,
        plot_bgcolor=COLOR_BG_DARK,
        font=dict(color="#FFFFFF"),
        height=alto,
        xaxis=dict(gridcolor=COLOR_SECONDARY, zerolinecolor=COLOR_SECONDARY),
        yaxis=dict(gridcolor=COLOR_SECONDARY, zerolinecolor=COLOR_SECONDARY),
        margin=dict(l=40, r=40, t=65, b=40),
        legend=dict(
            bgcolor="rgba(11, 19, 43, 0.7)",
            bordercolor=COLOR_SECONDARY,
            borderwidth=1,
        ),
    )
    return fig


# PESTAÑAS PARA LOS 4 GRUPOS DE CATEGORÍAS SOLICITADOS
tab1, tab2, tab3, tab4 = st.tabs([
    "1️⃣ PROGRAMA + NIVEL DE INGRESOS",
    "2️⃣ PROGRAMA + NIVEL DE INGRESO MAXIMO",
    "3️⃣ PROGRAMA + VALOR DE MATRICULA",
    "4️⃣ PROGRAMA + Valor en SMLMV",
])

# --- GRUPO 1: [PROGRAMA, NIVEL DE INGRESOS] ---
with tab1:
    df_g1 = (
        df_filtrado.groupby(
            ["PROGRAMA", "NIVEL DE INGRESOS"], dropna=False, as_index=False
        )
        .size()
        .rename(columns={"size": "Registros"})
    )
    fig1 = px.bar(
        df_g1,
        x="Registros",
        y="PROGRAMA",
        color="NIVEL DE INGRESOS",
        orientation="h",
        barmode="stack",
        color_discrete_sequence=PALETTE,
        labels={
            "Registros": "Cantidad de Registros",
            "PROGRAMA": "Programa Académico",
            "NIVEL DE INGRESOS": "Nivel de Ingresos",
        },
    )
    fig1.update_traces(marker_line_color=COLOR_BG_DARK, marker_line_width=0.8)
    st.plotly_chart(
        estilizar_figura(
            fig1, "Composición por Nivel de Ingresos según Programa", alto=560
        ),
        use_container_width=True,
    )
    st.markdown(
        """
    <div class="review-box">
        <strong>📌 Reseña - [PROGRAMA, NIVEL DE INGRESOS]:</strong><br>
        Este gráfico de barras apiladas muestra cómo se distribuyen los distintos niveles de ingresos dentro de cada programa académico. 
        Facilita comparar la diversidad socioeconómica entre programas y ver en cuáles predominan ciertos rangos de ingreso.
    </div>
    """,
        unsafe_allow_html=True,
    )

# --- GRUPO 2: [PROGRAMA, NIVEL DE INGRESO MAXIMO] ---
with tab2:
    df_g2 = (
        df_filtrado.groupby(
            ["PROGRAMA", "NIVEL DE INGRESO MAXIMO"],
            dropna=False,
            as_index=False,
        )
        .size()
        .rename(columns={"size": "Registros"})
    )
    fig2 = px.bar(
        df_g2,
        x="Registros",
        y="PROGRAMA",
        color="NIVEL DE INGRESO MAXIMO",
        orientation="h",
        barmode="group",
        color_discrete_sequence=PALETTE,
        labels={
            "Registros": "Cantidad de Registros",
            "PROGRAMA": "Programa Académico",
            "NIVEL DE INGRESO MAXIMO": "Nivel de Ingreso Máximo",
        },
    )
    fig2.update_traces(marker_line_color=COLOR_BG_DARK, marker_line_width=0.8)
    st.plotly_chart(
        estilizar_figura(
            fig2,
            "Comparativa de Nivel de Ingreso Máximo por Programa",
            alto=560,
        ),
        use_container_width=True,
    )
    st.markdown(
        """
    <div class="review-box">
        <strong>📌 Reseña - [PROGRAMA, NIVEL DE INGRESO MAXIMO]:</strong><br>
        Permite observar los topes máximos de ingreso asociados a cada programa. 
        Al contrastar los límites superiores por carrera se identifica qué programas cubren rangos de ingreso más amplios o más restringidos.
    </div>
    """,
        unsafe_allow_html=True,
    )

# --- GRUPO 3: [PROGRAMA, VALOR DE MATRICULA] ---
with tab3:
    df_g3 = (
        df_filtrado.groupby("PROGRAMA", as_index=False)["VALOR DE MATRICULA"]
        .mean()
        .dropna()
        .sort_values(by="VALOR DE MATRICULA", ascending=True)
    )
    fig3 = px.bar(
        df_g3,
        x="VALOR DE MATRICULA",
        y="PROGRAMA",
        orientation="h",
        color="VALOR DE MATRICULA",
        color_continuous_scale=[COLOR_SECONDARY, COLOR_ACCENT, "#6FFFE9"],
        labels={
            "VALOR DE MATRICULA": "Matrícula Promedio ($ COP)",
            "PROGRAMA": "Programa Académico",
        },
    )
    fig3.update_traces(marker_line_color=COLOR_BG_DARK, marker_line_width=1)
    st.plotly_chart(
        estilizar_figura(
            fig3, "Valor Promedio de Matrícula ($ COP) por Programa", alto=560
        ),
        use_container_width=True,
    )
    st.markdown(
        """
    <div class="review-box">
        <strong>📌 Reseña - [PROGRAMA, VALOR DE MATRICULA]:</strong><br>
        Ordena los programas según el valor promedio de matrícula en pesos colombianos. 
        Es ideal para ubicar de un vistazo las opciones de menor y mayor costo promedio dentro del filtrado actual.
    </div>
    """,
        unsafe_allow_html=True,
    )

# --- GRUPO 4: [PROGRAMA, Valor en SMLMV] ---
with tab4:
    df_g4 = (
        df_filtrado.groupby("PROGRAMA", as_index=False)["Valor en SMLMV"]
        .mean()
        .dropna()
        .sort_values(by="Valor en SMLMV", ascending=True)
    )
    fig4 = px.bar(
        df_g4,
        x="Valor en SMLMV",
        y="PROGRAMA",
        orientation="h",
        color="Valor en SMLMV",
        color_continuous_scale=[COLOR_SECONDARY, COLOR_ACCENT, "#6FFFE9"],
        labels={
            "Valor en SMLMV": "Promedio en SMLMV",
            "PROGRAMA": "Programa Académico",
        },
    )
    fig4.update_traces(marker_line_color=COLOR_BG_DARK, marker_line_width=1)
    st.plotly_chart(
        estilizar_figura(
            fig4, "Valor Promedio en SMLMV por Programa", alto=560
        ),
        use_container_width=True,
    )
    st.markdown(
        """
    <div class="review-box">
        <strong>📌 Reseña - [PROGRAMA, Valor en SMLMV]:</strong><br>
        Muestra el costo promedio de cada programa medido en Salarios Mínimos Legales Mensuales Vigentes (SMLMV). 
        Permite comparar la carga relativa en salarios mínimos entre programas sin depender únicamente del valor nominal en pesos.
    </div>
    """,
        unsafe_allow_html=True,
    )