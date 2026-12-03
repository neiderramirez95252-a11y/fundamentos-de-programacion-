import os

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

# Ejecutar en la terminal (con el entorno .venv activado):
#   streamlit run main.py

st.set_page_config(page_title="Resistencia del concreto", page_icon="🏗️", layout="wide")

CARPETA = os.path.dirname(os.path.abspath(__file__))
RUTA_DATOS = os.path.join(CARPETA, "concreto_limpio.csv")

CON, SIN = "Con escoria o ceniza", "Sin escoria ni ceniza"
COLORES = alt.Scale(domain=[CON, SIN], range=["#137C72", "#254F73"])
COLOR_EDAD = alt.Scale(domain=["7 días", "28 días"], range=["#F28E2B", "#2E86AB"])
MATERIALES = ["cemento_kg_m3", "escoria_kg_m3", "ceniza_kg_m3", "agua_kg_m3",
              "superplastificante_kg_m3", "agregado_grueso_kg_m3", "agregado_fino_kg_m3"]


def numero(valor, decimales=0):
    """Formato colombiano: punto de miles y coma decimal."""
    texto = f"{valor:,.{decimales}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


# ----------------------------------------------------------------------
# Funciones
# ----------------------------------------------------------------------
@st.cache_data
def cargar_datos():
    """Tabla limpia: 1.005 ensayos (la base original tiene 1.030; se quitaron 25 repetidos)."""
    return pd.read_csv(RUTA_DATOS)


def emparejar(df):
    """Une el ensayo a 7 días y el de 28 días de una misma receta (mismas cantidades de los 7 ingredientes).
    Si una receta se ensayó varias veces a la misma edad, se usa su promedio."""
    ensayos = df[df["edad_dias"].isin([7, 28])]
    mezclas = ensayos.pivot_table(index=MATERIALES + ["tipo_mezcla"], columns="edad_dias",
                                  values="resistencia_mpa", aggfunc="mean")
    if 7 not in mezclas.columns or 28 not in mezclas.columns:
        return pd.DataFrame(columns=MATERIALES + ["tipo_mezcla", "mpa_7", "mpa_28", "aumento_mpa"])
    mezclas = mezclas.dropna(subset=[7, 28]).reset_index().rename(columns={7: "mpa_7", 28: "mpa_28"})
    mezclas.columns.name = None
    mezclas = mezclas[MATERIALES + ["tipo_mezcla", "mpa_7", "mpa_28"]]
    mezclas["aumento_mpa"] = mezclas["mpa_28"] - mezclas["mpa_7"]
    return mezclas.round(2)


@st.cache_data
def entrenar_predictor(mezclas):
    """Aprende qué fracción de la resistencia a 28 días se alcanza a los 7 días.
    Se calcula con el 80 % de las mezclas (entrenamiento) y se evalúa con el 20 % restante (prueba)."""
    entrenamiento = mezclas.sample(frac=0.8, random_state=1)
    prueba = mezclas.drop(entrenamiento.index).copy()
    fraccion = float((entrenamiento["mpa_7"] / entrenamiento["mpa_28"]).median())
    prueba["prediccion_28"] = prueba["mpa_7"] / fraccion
    prueba["error"] = prueba["prediccion_28"] - prueba["mpa_28"]
    return fraccion, entrenamiento, prueba


def revisar_diseno(prueba, resistencia_diseno):
    """Compara lo que predijo el programa con lo que midió el laboratorio a los 28 días."""
    real = prueba["mpa_28"] >= resistencia_diseno
    pred = prueba["prediccion_28"] >= resistencia_diseno
    return {
        "cumple_bien": int((real & pred).sum()),
        "falla_escapada": int((~real & pred).sum()),
        "falsa_alarma": int((real & ~pred).sum()),
        "no_cumple_bien": int((~real & ~pred).sum()),
        "aciertos": float((real == pred).mean() * 100),
    }


df = cargar_datos()
todas = emparejar(df)
fraccion, entrenamiento, prueba = entrenar_predictor(todas)
error_medio = float(prueba["error"].abs().mean())

# ----------------------------------------------------------------------
# Título y filtros
# ----------------------------------------------------------------------
st.title("🏗️ :blue[Resistencia del concreto a los 7 y 28 días]")
st.write(
    "Control de calidad en obra: análisis de **1.005 ensayos de compresión** de cilindros de concreto para "
    "saber cuánto gana resistencia una mezcla entre los 7 y los 28 días, predecir a tiempo si va a cumplir "
    "la resistencia de diseño y estimar cuánto cuesta el cemento de cada receta."
)

st.sidebar.header("🔎 Filtros")
tipos = st.sidebar.multiselect("Tipo de mezcla", [CON, SIN], default=[CON, SIN])
limites = (int(np.floor(df["agua_kg_m3"].min())), int(np.ceil(df["agua_kg_m3"].max())))
agua_min, agua_max = st.sidebar.slider("Agua por m³ de concreto (kg)", limites[0], limites[1], limites)
filtrado = df[df["tipo_mezcla"].isin(tipos) & df["agua_kg_m3"].between(agua_min, agua_max)]
if filtrado.empty:
    st.warning("No hay ensayos con esos filtros. Cambia la selección en la barra lateral.")
    st.stop()
mezclas = emparejar(filtrado)
st.sidebar.write(f"Ensayos seleccionados: **{numero(len(filtrado))}**")
st.sidebar.write(f"Mezclas con 7 y 28 días: **{numero(len(mezclas))}**")
st.sidebar.caption("«Con escoria o ceniza» son las recetas que llevan al menos uno de esos dos materiales "
                   "además del cemento. Los filtros cambian todas las pestañas menos «Predicción a 28 días».")

c1, c2, c3, c4 = st.columns(4)
c1.metric("🧪 Ensayos analizados", numero(len(filtrado)))
c2.metric("🔗 Mezclas con 7 y 28 días", numero(len(mezclas)))
sin_datos = mezclas.empty
c3.metric("📅 Promedio a 7 días", "Sin datos" if sin_datos else numero(mezclas["mpa_7"].mean(), 2) + " MPa")
c4.metric("📈 Promedio a 28 días", "Sin datos" if sin_datos else numero(mezclas["mpa_28"].mean(), 2) + " MPa")

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["📘 Contexto", "📋 Datos y exploración", "📈 7 vs. 28 días", "🤖 Predicción a 28 días", "💰 Costos del cemento"]
)

# ----------------------------------------------------------------------
# 1. Contexto
# ----------------------------------------------------------------------
with tab1:
    st.header("⚡ La problemática")
    st.write(
        "La resistencia a compresión del concreto se verifica normalmente a los **28 días** de fundido. "
        "Esperar casi un mes para saber si una losa, una columna o una viga alcanzó la resistencia de diseño "
        "retrasa la obra; y si el resultado sale bajo, ya hay más estructura construida encima de ese concreto."
    )
    st.header("⚡ La solución propuesta")
    st.write(
        "Usar los ensayos de **7 días**, que se tienen tres semanas antes, para estimar la resistencia a los "
        "28 días. Con los datos se mide cuánto gana una mezcla en ese tiempo, se construye una regla sencilla "
        "de predicción y se revisa en qué se equivoca. Así el ingeniero puede actuar a tiempo."
    )
    st.subheader("Los datos")
    st.write(
        "Base *Concrete Compressive Strength* (I-Cheng Yeh, UCI Machine Learning Repository): 1.030 ensayos "
        "de laboratorio. Cada fila dice cuántos kilos de cada ingrediente lleva 1 m³ de concreto, a qué edad "
        "se ensayó el cilindro y qué resistencia dio, en megapascales (MPa)."
    )
    st.subheader("La limpieza")
    st.write(
        "Al limpiar la tabla con Pandas se encontraron **25 ensayos repetidos** (filas idénticas), que se "
        "eliminaron. No había datos vacíos. Se tradujeron los nombres de las columnas y se agregó el tipo de "
        "mezcla. Quedaron **1.005 ensayos**. Al unir cada receta ensayada a los 7 días con la misma receta "
        "ensayada a los 28 días se obtienen **115 mezclas comparables**."
    )
    st.subheader("¿Qué es un MPa?")
    st.write(
        "Es la carga que soporta cada milímetro cuadrado del cilindro antes de romperse: 1 MPa = 1 N/mm², "
        "unos 10 kg sobre cada cm². Un concreto de 21 MPa (3.000 psi) es típico en vivienda y uno de "
        "28 MPa (4.000 psi) en edificios y puentes."
    )
    st.caption("Fuente: I-Cheng Yeh · UCI Machine Learning Repository · DOI 10.24432/C5PK67 · CC BY 4.0.")

# ----------------------------------------------------------------------
# 2. Datos y exploración
# ----------------------------------------------------------------------
with tab2:
    st.header("⚡ Las medidas de cada ensayo")
    st.markdown(
        "- **Cemento, escoria, ceniza, agua, superplastificante, agregado grueso y fino:** kilos por m³ de concreto.\n"
        "- **Escoria y ceniza volante:** subproductos industriales que reemplazan parte del cemento; ganan "
        "resistencia más despacio.\n"
        "- **Edad:** días entre el vaciado del cilindro y el ensayo.\n"
        "- **Resistencia:** carga máxima de compresión que soportó el cilindro, en MPa."
    )

    st.subheader("Exploración inicial: ¿a qué edades se hicieron los ensayos?")
    g1, g2 = st.columns(2)
    with g1:
        conteo_edad = filtrado["edad_dias"].value_counts().sort_index().reset_index()
        conteo_edad.columns = ["Edad (días)", "Ensayos"]
        barras_edad = alt.Chart(conteo_edad).mark_bar(color="#137C72").encode(
            x=alt.X("Edad (días):O", axis=alt.Axis(labelAngle=0)),
            y="Ensayos:Q",
            tooltip=["Edad (días)", "Ensayos"],
        ).properties(height=320, title="Número de ensayos por edad")
        st.altair_chart(barras_edad, width="stretch")
    with g2:
        caja_edad = alt.Chart(filtrado).mark_boxplot(size=50, extent=1.5, color="#A0CDBE").encode(
            x=alt.X("edad_dias:Q", title="Edad (días)"),
        ).properties(height=320, title="Diagrama de caja de la edad")
        st.altair_chart(caja_edad, width="stretch")
    st.write(
        f"La mayoría de los ensayos se hicieron a los 28 días; la mediana de la edad es "
        f"{numero(filtrado['edad_dias'].median())} días y el promedio {numero(filtrado['edad_dias'].mean(), 1)}. "
        "Los puntos sueltos del diagrama de caja son los ensayos a edades muy largas (más de 100 días)."
    )

    st.subheader("Comparar un ingrediente entre tipos de mezcla")
    medidas = {"Cemento (kg/m³)": "cemento_kg_m3", "Agua (kg/m³)": "agua_kg_m3",
               "Superplastificante (kg/m³)": "superplastificante_kg_m3", "Escoria (kg/m³)": "escoria_kg_m3",
               "Ceniza volante (kg/m³)": "ceniza_kg_m3", "Resistencia (MPa)": "resistencia_mpa"}
    elegida = st.selectbox("Medida", list(medidas.keys()))
    caja = alt.Chart(filtrado).mark_boxplot(size=60, extent=1.5).encode(
        x=alt.X("tipo_mezcla:N", title="Tipo de mezcla", axis=alt.Axis(labelAngle=0)),
        y=alt.Y(f"{medidas[elegida]}:Q", title=elegida),
        color=alt.Color("tipo_mezcla:N", scale=COLORES, legend=None),
    ).properties(height=380)
    st.altair_chart(caja, width="stretch")
    st.caption(
        "Cómo leer el diagrama de caja: la línea del centro es la mediana (el ensayo del medio); la caja contiene "
        "la mitad de los ensayos; los bigotes llegan hasta los valores normales y los puntos sueltos son ensayos "
        "fuera de lo común."
    )

    st.subheader("Mediana de cada medida según el tipo de mezcla")
    resumen = filtrado.groupby("tipo_mezcla")[["cemento_kg_m3", "agua_kg_m3", "superplastificante_kg_m3",
                                                "edad_dias", "resistencia_mpa"]].median().round(2)
    resumen.columns = ["Cemento (kg/m³)", "Agua (kg/m³)", "Superplastificante (kg/m³)", "Edad (días)", "Resistencia (MPa)"]
    resumen.index.name = "Tipo de mezcla"
    st.dataframe(resumen, width="stretch")

    st.subheader("¿Cómo gana resistencia el concreto con el tiempo?")
    por_edad = filtrado[filtrado["edad_dias"] <= 120].groupby(["edad_dias", "tipo_mezcla"])["resistencia_mpa"] \
        .mean().round(2).reset_index()
    curva_edad = alt.Chart(por_edad).mark_line(point=True).encode(
        x=alt.X("edad_dias:Q", title="Edad (días)"),
        y=alt.Y("resistencia_mpa:Q", title="Resistencia promedio (MPa)"),
        color=alt.Color("tipo_mezcla:N", scale=COLORES, title="Tipo de mezcla"),
        tooltip=["edad_dias", "tipo_mezcla", "resistencia_mpa"],
    ).properties(height=340)
    st.altair_chart(curva_edad, width="stretch")
    st.write("La resistencia sube rápido las primeras semanas y luego cada vez más despacio. Cada punto es el "
             "promedio de recetas distintas, por eso la curva tiene saltos: para comparar la misma receta a dos "
             "edades está la pestaña «7 vs. 28 días».")

    with st.expander("📋 Ver la tabla de datos limpios (primeros 200 ensayos)"):
        st.dataframe(filtrado.head(200), width="stretch", hide_index=True)

# ----------------------------------------------------------------------
# 3. 7 vs. 28 días
# ----------------------------------------------------------------------
with tab3:
    st.header("⚡ ¿Cuánto gana una mezcla entre los 7 y los 28 días?")
    if mezclas.empty:
        st.info("Ninguna receta de esta selección tiene ensayos a las dos edades. Amplía los filtros.")
    else:
        st.write(
            f"Se comparan las **mismas {len(mezclas)} recetas** a las dos edades, así que la diferencia se debe "
            "al tiempo de curado y no a cambios en la mezcla."
        )
        col_a, col_b = st.columns(2)
        with col_a:
            st.subheader("Resistencia promedio a ambas edades")
            promedios = pd.DataFrame({"Edad": ["7 días", "28 días"],
                                      "MPa": [mezclas["mpa_7"].mean().round(2), mezclas["mpa_28"].mean().round(2)]})
            barras = alt.Chart(promedios).mark_bar(size=70).encode(
                x=alt.X("Edad:N", sort=["7 días", "28 días"], axis=alt.Axis(labelAngle=0)),
                y=alt.Y("MPa:Q", title="Resistencia promedio (MPa)"),
                color=alt.Color("Edad:N", scale=COLOR_EDAD, legend=None),
                tooltip=["Edad", "MPa"],
            )
            etiquetas = barras.mark_text(dy=-10, fontSize=16, fontWeight="bold").encode(text="MPa:Q", color=alt.value("black"))
            st.altair_chart((barras + etiquetas).properties(height=320), width="stretch")
            st.write(f"La resistencia promedio pasa de **{numero(promedios['MPa'][0], 2)} MPa** a "
                     f"**{numero(promedios['MPa'][1], 2)} MPa**: un aumento de "
                     f"{numero(mezclas['aumento_mpa'].mean(), 2)} MPa.")
        with col_b:
            st.subheader("Proporción de mezclas por tipo")
            conteo = mezclas["tipo_mezcla"].value_counts().reset_index()
            conteo.columns = ["Tipo", "Mezclas"]
            torta = alt.Chart(conteo).mark_arc(innerRadius=60).encode(
                theta="Mezclas:Q", color=alt.Color("Tipo:N", scale=COLORES), tooltip=["Tipo", "Mezclas"]
            ).properties(height=320)
            st.altair_chart(torta, width="stretch")
            st.write(f"{(mezclas['tipo_mezcla'] == CON).sum()} mezclas llevan escoria o ceniza y "
                     f"{(mezclas['tipo_mezcla'] == SIN).sum()} solo cemento.")

        st.subheader("Cada receta: resistencia a 7 días vs. 28 días")
        limite = float(max(mezclas["mpa_7"].max(), mezclas["mpa_28"].max()) * 1.05)
        puntos = alt.Chart(mezclas).mark_circle(size=70, opacity=0.75).encode(
            x=alt.X("mpa_7:Q", title="Resistencia a 7 días (MPa)", scale=alt.Scale(domain=[0, limite])),
            y=alt.Y("mpa_28:Q", title="Resistencia a 28 días (MPa)", scale=alt.Scale(domain=[0, limite])),
            color=alt.Color("tipo_mezcla:N", scale=COLORES, title="Tipo de mezcla"),
            tooltip=["tipo_mezcla", "cemento_kg_m3", "agua_kg_m3", "mpa_7", "mpa_28", "aumento_mpa"],
        )
        diagonal = alt.Chart(pd.DataFrame({"x": [0, limite], "y": [0, limite]})).mark_line(
            color="black", strokeDash=[6, 4]).encode(x="x:Q", y="y:Q")
        st.altair_chart((puntos + diagonal).properties(height=420), width="stretch")
        mayores = int((mezclas["aumento_mpa"] > 0).sum())
        st.write(f"Cada punto es una receta. La línea punteada marca «igual resistencia a las dos edades». "
                 f"**{mayores} de {len(mezclas)}** mezclas quedan por encima: fueron más resistentes a los 28 días.")

        col_c, col_d = st.columns(2)
        with col_c:
            st.subheader("Distribución del aumento")
            hist = alt.Chart(mezclas).mark_bar(color="#137C72").encode(
                x=alt.X("aumento_mpa:Q", bin=alt.Bin(maxbins=15), title="Aumento entre 7 y 28 días (MPa)"),
                y=alt.Y("count():Q", title="Número de mezclas"),
            ).properties(height=300)
            st.altair_chart(hist, width="stretch")
            st.write(f"El aumento va de {numero(mezclas['aumento_mpa'].min(), 2)} a "
                     f"{numero(mezclas['aumento_mpa'].max(), 2)} MPa.")
        with col_d:
            st.subheader("Aumento según el tipo de mezcla")
            caja_aumento = alt.Chart(mezclas).mark_boxplot(size=60, extent=1.5).encode(
                x=alt.X("tipo_mezcla:N", title="Tipo de mezcla", axis=alt.Axis(labelAngle=0)),
                y=alt.Y("aumento_mpa:Q", title="Aumento (MPa)"),
                color=alt.Color("tipo_mezcla:N", scale=COLORES, legend=None),
            ).properties(height=300)
            st.altair_chart(caja_aumento, width="stretch")
            medianas = mezclas.groupby("tipo_mezcla")["aumento_mpa"].median()
            st.write("Mediana del aumento: " + " · ".join(f"{t}: {numero(v, 2)} MPa" for t, v in medianas.items()) + ".")

# ----------------------------------------------------------------------
# 4. Predicción a 28 días
# ----------------------------------------------------------------------
with tab4:
    st.header("⚡ Predictor sencillo")
    st.write(
        f"Regla aprendida con los datos: a los 7 días una mezcla alcanza, en la mediana, el "
        f"**{numero(fraccion * 100, 1)} %** de su resistencia a 28 días. Entonces "
        f"**resistencia a 28 días ≈ resistencia a 7 días ÷ {numero(fraccion, 3)}**. La fracción se calculó con "
        f"{len(entrenamiento)} mezclas (80 %) y se probó con las otras {len(prueba)}, que el programa no había visto."
    )
    p1, p2 = st.columns(2)
    p1.metric("📐 Fracción a 7 días", f"{numero(fraccion * 100, 1)} %")
    p2.metric("📏 Error promedio en la prueba", f"{numero(error_medio, 2)} MPa")

    st.subheader("Calculadora")
    valor_7 = st.number_input("Resistencia medida a los 7 días (MPa)", min_value=1.0, max_value=80.0, value=18.0, step=0.5)
    st.success(f"Resistencia esperada a los 28 días: **{numero(valor_7 / fraccion, 1)} MPa** "
               f"(± {numero(error_medio, 1)} MPa de error típico).")

    st.subheader("Predicción vs. valor real (mezclas de prueba)")
    tope = float(max(prueba["mpa_28"].max(), prueba["prediccion_28"].max()) * 1.05)
    puntos_pred = alt.Chart(prueba).mark_circle(size=90, opacity=0.8).encode(
        x=alt.X("mpa_28:Q", title="Resistencia real a 28 días (MPa)", scale=alt.Scale(domain=[0, tope])),
        y=alt.Y("prediccion_28:Q", title="Resistencia predicha (MPa)", scale=alt.Scale(domain=[0, tope])),
        color=alt.Color("tipo_mezcla:N", scale=COLORES, title="Tipo de mezcla"),
        tooltip=["tipo_mezcla", "mpa_7", "mpa_28", alt.Tooltip("prediccion_28:Q", format=".2f")],
    )
    linea_ideal = alt.Chart(pd.DataFrame({"x": [0, tope], "y": [0, tope]})).mark_line(
        color="black", strokeDash=[6, 4]).encode(x="x:Q", y="y:Q")
    st.altair_chart((puntos_pred + linea_ideal).properties(height=380), width="stretch")
    st.write("Si la predicción fuera perfecta, todos los puntos quedarían sobre la línea punteada. Los puntos por "
             "encima son mezclas a las que el programa les dio más resistencia de la que tuvieron.")

    st.subheader("¿Cumple la resistencia de diseño? (matriz de confusión)")
    diseno = st.slider("Resistencia de diseño f'c (MPa)", 14, 56, 28, 1)
    m = revisar_diseno(prueba, diseno)
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("✅ Cumple y se predijo bien", m["cumple_bien"])
    k2.metric("🚨 No cumple y no se detectó", m["falla_escapada"])
    k3.metric("🔔 Falsas alarmas", m["falsa_alarma"])
    k4.metric("🎯 Aciertos", f"{numero(m['aciertos'], 1)} %")
    tabla = pd.DataFrame(
        [["Cumple", "Cumple", m["cumple_bien"]], ["Cumple", "No cumple", m["falsa_alarma"]],
         ["No cumple", "Cumple", m["falla_escapada"]], ["No cumple", "No cumple", m["no_cumple_bien"]]],
        columns=["Real", "Predicho", "Mezclas"],
    )
    calor = alt.Chart(tabla).mark_rect().encode(
        x=alt.X("Predicho:N", title="Lo que predijo el programa", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("Real:N", title="Lo que midió el laboratorio a 28 días"),
        color=alt.Color("Mezclas:Q", scale=alt.Scale(scheme="blues"), legend=None),
    )
    textos = alt.Chart(tabla).mark_text(fontSize=22, fontWeight="bold").encode(
        x="Predicho:N", y="Real:N", text="Mezclas:Q",
        color=alt.condition(alt.datum.Mezclas > max(tabla["Mezclas"]) / 2, alt.value("white"), alt.value("black")),
    )
    st.altair_chart((calor + textos).properties(height=260), width="stretch")
    st.write(
        "La diagonal son los aciertos. Lo más peligroso es una **mezcla que no cumple y no se detectó**: el "
        "programa dijo que iba a llegar a la resistencia de diseño y el laboratorio dijo que no. Una **falsa "
        "alarma** solo cuesta esperar el ensayo de 28 días para confirmar."
    )
    st.caption("Este predictor es una primera aproximación con una sola regla. Usar también la cantidad de cemento, "
               "agua y adiciones (por ejemplo, con una regresión) podría reducir el error.")

# ----------------------------------------------------------------------
# 5. Costos del cemento
# ----------------------------------------------------------------------
with tab5:
    st.header("⚡ ¿Cuánto cuesta el cemento de cada mezcla?")
    if mezclas.empty:
        st.info("Ninguna receta de esta selección tiene ensayos a las dos edades. Amplía los filtros.")
    else:
        precio_saco = st.number_input("Precio de un saco de cemento de 50 kg (COP)", min_value=10000,
                                      max_value=100000, value=35000, step=1000)
        costos = mezclas.copy()
        costos["costo_cemento_cop_m3"] = costos["cemento_kg_m3"] * precio_saco / 50
        costos["cop_por_mpa"] = costos["costo_cemento_cop_m3"] / costos["mpa_28"]

        s1, s2, s3 = st.columns(3)
        s1.metric("💵 Costo promedio por m³", f"${numero(costos['costo_cemento_cop_m3'].mean())}")
        s2.metric("📦 Total (1 m³ de cada mezcla)", f"${numero(costos['costo_cemento_cop_m3'].sum())}")
        s3.metric("⚖️ Costo por cada MPa a 28 días", f"${numero(costos['cop_por_mpa'].median())}")

        col_e, col_f = st.columns(2)
        with col_e:
            st.subheader("Costo promedio por tipo de mezcla")
            prom = costos.groupby("tipo_mezcla")["costo_cemento_cop_m3"].mean().round(0).reset_index()
            barras_costo = alt.Chart(prom).mark_bar(size=70).encode(
                x=alt.X("tipo_mezcla:N", title="Tipo de mezcla", axis=alt.Axis(labelAngle=0)),
                y=alt.Y("costo_cemento_cop_m3:Q", title="COP por m³"),
                color=alt.Color("tipo_mezcla:N", scale=COLORES, legend=None),
                tooltip=["tipo_mezcla", alt.Tooltip("costo_cemento_cop_m3:Q", format=",.0f")],
            ).properties(height=320)
            st.altair_chart(barras_costo, width="stretch")
            st.write("Las mezclas con escoria o ceniza usan menos cemento, así que su costo en cemento es menor.")
        with col_f:
            st.subheader("Más cemento, ¿más resistencia?")
            disp_costo = alt.Chart(costos).mark_circle(size=70, opacity=0.75).encode(
                x=alt.X("costo_cemento_cop_m3:Q", title="Costo del cemento (COP por m³)"),
                y=alt.Y("mpa_28:Q", title="Resistencia a 28 días (MPa)"),
                color=alt.Color("tipo_mezcla:N", scale=COLORES, title="Tipo de mezcla"),
                tooltip=["tipo_mezcla", "cemento_kg_m3", "mpa_28", alt.Tooltip("costo_cemento_cop_m3:Q", format=",.0f")],
            ).properties(height=320)
            st.altair_chart(disp_costo, width="stretch")
            st.write("En general, más cemento da más resistencia, pero hay mezclas baratas que resisten tanto como "
                     "otras más caras: la escoria, la ceniza y el agua también cuentan.")

        st.caption("Solo se estima el costo del cemento; no se incluyen agregados, aditivos, transporte ni mano de obra.")
        with st.expander("📋 Ver las mezclas comparables"):
            tabla_mezclas = costos[["tipo_mezcla", "cemento_kg_m3", "agua_kg_m3", "mpa_7", "mpa_28",
                                    "aumento_mpa", "costo_cemento_cop_m3"]].round(2)
            tabla_mezclas.columns = ["Tipo", "Cemento (kg/m³)", "Agua (kg/m³)", "7 días (MPa)", "28 días (MPa)",
                                     "Aumento (MPa)", "Cemento (COP/m³)"]
            st.dataframe(tabla_mezclas, width="stretch", hide_index=True)
