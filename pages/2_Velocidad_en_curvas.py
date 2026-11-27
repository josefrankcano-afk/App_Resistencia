# ============================================================
# LABORATORIO CIENTÍFICO FERROVIARIO
# EXPERIMENTO 02 | MODELO DE VELOCIDAD - CURVAS Y TANGENTES
# ============================================================

import io
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

RAIZ = Path(__file__).resolve().parent.parent
ASSETS = RAIZ / "assets"
DATOS_DEFECTO = RAIZ / "datos" / "SEGMENTO PK PARAMETROS_CURVAS.xlsx"

# ============================================================
# 1. CONFIGURACIÓN E IDENTIDAD
# ============================================================

st.set_page_config(page_title="Velocidad en curvas | Laboratorio Ferroviario", layout="wide")

GUINDA = "#6C1D45"
GRIS = "#58595B"
AZUL = "#2EA3D6"
st.markdown(
    f"""<style>
    h1, h2, h3, h4 {{ color: {GUINDA} !important; }}
    [data-testid="stMetricValue"] {{ color: {GUINDA}; font-size: 1.45rem; }}
    [data-testid="stMetric"] {{
        border-left: 6px solid {GUINDA} !important;
        background: linear-gradient(135deg, #FFFFFF 0%, #F7EFF3 100%);
        box-shadow: 0 2px 8px rgba(108, 29, 69, 0.10);
    }}
    .franja-ipn {{ height: 6px; border-radius: 3px; margin: 0.2rem 0 1rem; background: {GUINDA}; }}
    </style>""",
    unsafe_allow_html=True
)

col_ipn, col_titulo, col_upiip = st.columns([1, 4, 1], vertical_alignment="center")
col_ipn.image(str(ASSETS / "logo_ipn.png"), width="stretch")
col_upiip.image(str(ASSETS / "logo_upiip.png"), width="stretch")
with col_titulo:
    st.title("Laboratorio Científico Ferroviario")
    st.subheader("Experimento 02 | Velocidad en curvas y tangentes")
    st.write("Velocidad límite por curvatura a lo largo del trazado, a partir del radio y el peralte.")
st.markdown('<div class="franja-ipn"></div>', unsafe_allow_html=True)

# ============================================================
# 2. PARÁMETROS
# ============================================================

st.sidebar.header("Vía y peralte")
g = st.sidebar.number_input("Gravedad g [m/s²]", value=9.81, format="%.2f")
d = st.sidebar.number_input("Ancho de vía d [mm]", min_value=1.0, value=1435.0)
h = st.sidebar.number_input("Peralte h [mm]", min_value=0.0, value=152.4)
gamma_sc = st.sidebar.number_input("Aceleración sin compensar γsc [m/s²]", value=0.65, format="%.2f")
V_limite = st.sidebar.number_input("Velocidad límite en tangente [km/h]", min_value=1.0, value=300.0)

st.sidebar.header("Clasificación de radios")
R_cerrada = st.sidebar.number_input("Curva cerrada: R ≤ [m]", min_value=1.0, value=500.0)
R_media = st.sidebar.number_input("Curva media: R ≤ [m]", min_value=1.0, value=3000.0)

st.sidebar.header("Análisis del radio menor")
gamma_ins = st.sidebar.number_input("γ insuficiencia (V máx) [m/s²]", value=0.65, format="%.2f")
gamma_exc = st.sidebar.number_input("γ exceso (V mín) [m/s²]", value=-0.59, format="%.2f")
peralte_max = st.sidebar.number_input("Peralte máximo a graficar [mm]", min_value=1.0, value=190.0)

st.sidebar.header("Gráfica")
ventana = st.sidebar.number_input("Ventana de navegación [km]", min_value=1.0, value=30.0)

if R_cerrada >= R_media:
    st.error("El radio límite de curva cerrada debe ser menor que el de curva media.")
    st.stop()

# ============================================================
# 3. CARGA DE DATOS
# ============================================================

def leer_xlsx(contenido):
    """Lee la primera hoja de un .xlsx con la biblioteca estándar (sin openpyxl)."""
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(io.BytesIO(contenido)) as z:
        compartidas = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", ns):
                compartidas.append("".join(t.text or "" for t in si.iter(f"{{{ns['m']}}}t")))
        hojas = sorted(n for n in z.namelist() if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n))
        hoja = ET.fromstring(z.read("xl/worksheets/sheet1.xml" if "xl/worksheets/sheet1.xml" in hojas else hojas[0]))

    def col_idx(ref):
        letras = re.match(r"[A-Z]+", ref).group()
        n = 0
        for ch in letras:
            n = n * 26 + ord(ch) - 64
        return n - 1

    filas = []
    for fila in hoja.iter(f"{{{ns['m']}}}row"):
        valores = {}
        for c in fila.findall("m:c", ns):
            tipo, v = c.get("t"), c.find("m:v", ns)
            if tipo == "s" and v is not None:
                valor = compartidas[int(v.text)]
            elif tipo == "inlineStr":
                valor = "".join(t.text or "" for t in c.iter(f"{{{ns['m']}}}t"))
            elif v is None:
                valor = None
            elif tipo in ("str", "e"):
                valor = v.text
            elif tipo == "b":
                valor = v.text == "1"
            else:
                num = float(v.text)
                valor = int(num) if num.is_integer() else num
            valores[col_idx(c.get("r"))] = valor
        if valores:
            filas.append([valores.get(i) for i in range(max(valores) + 1)])

    ancho = max(len(f) for f in filas)
    filas = [f + [None] * (ancho - len(f)) for f in filas]
    encabezado = [str(x).strip() if x is not None else f"col_{i}" for i, x in enumerate(filas[0])]
    return pd.DataFrame(filas[1:], columns=encabezado)


def leer_archivo(nombre, contenido):
    if nombre.lower().endswith(".csv"):
        return pd.read_csv(io.BytesIO(contenido))
    return leer_xlsx(contenido)


archivo = st.file_uploader(
    "Archivo del trazado (.xlsx o .csv) con columnas PK, SEGMENTO y RADIO",
    type=["xlsx", "csv"]
)

if archivo is not None:
    df = leer_archivo(archivo.name, archivo.getvalue())
    st.caption(f"Datos: {archivo.name}")
elif DATOS_DEFECTO.exists():
    df = leer_xlsx(DATOS_DEFECTO.read_bytes())
    st.caption(f"Datos: {DATOS_DEFECTO.name} (archivo del repositorio)")
else:
    st.info(
        "Sube el archivo del trazado para iniciar el análisis. "
        "Debe tener las columnas **PK** (por ejemplo 12+345), **SEGMENTO** "
        "(CURVA o TANGENTE) y **RADIO** en metros, con signo según el sentido de la curva."
    )
    st.stop()

df.columns = df.columns.str.strip()
faltan = {"PK", "SEGMENTO", "RADIO"} - set(df.columns)
if faltan:
    st.error(f"Faltan columnas en el archivo: {', '.join(sorted(faltan))}")
    st.stop()

df["SEGMENTO"] = df["SEGMENTO"].astype(str).str.strip().str.upper()
df["RADIO"] = pd.to_numeric(df["RADIO"], errors="coerce")
df = df.dropna(subset=["PK"]).copy()

# ============================================================
# 4. CONVERTIR PK
# ============================================================

def convertir_pk(pk):
    pk = str(pk).strip()
    if "+" in pk:
        km, m = pk.split("+", 1)
        return float(km) * 1000 + float(m)
    try:
        return float(pk)
    except ValueError:
        return np.nan

df["PK_m"] = df["PK"].apply(convertir_pk)
df = df.dropna(subset=["PK_m"]).sort_values("PK_m").reset_index(drop=True)
df["PK_km"] = df["PK_m"] / 1000

# ============================================================
# 5. IDENTIFICAR CURVAS Y TANGENTES
# ============================================================

es_curva = (df["SEGMENTO"] == "CURVA") & df["RADIO"].notna() & (df["RADIO"] != 0)
R = df["RADIO"].abs()

curva_cerrada = es_curva & (R <= R_cerrada)
curva_media = es_curva & (R > R_cerrada) & (R <= R_media)
curva_suave = es_curva & (R > R_media)

if not es_curva.any():
    st.warning("El archivo no contiene curvas con radio válido.")
    st.stop()

# ============================================================
# 6. CALCULAR VELOCIDAD
# V = 3.6 √[R(γsc + g·h/d)]
# ============================================================

df["V_teorica_kmh"] = np.nan
df.loc[es_curva, "V_teorica_kmh"] = 3.6 * np.sqrt(R[es_curva] * (gamma_sc + g * h / d))

# Tangentes = velocidad límite; curvas = mínimo entre la teórica y el límite
df["V_max_kmh"] = V_limite
df.loc[es_curva, "V_max_kmh"] = np.minimum(df.loc[es_curva, "V_teorica_kmh"], V_limite)

# ============================================================
# 7. ANÁLISIS ESTADÍSTICO
# ============================================================

curvas = df.loc[es_curva, ["PK", "RADIO", "V_max_kmh"]].copy()
curvas["R_abs"] = curvas["RADIO"].abs()

# Identificar cada curva física una sola vez
curvas["GRUPO"] = (
    curvas["RADIO"].ne(curvas["RADIO"].shift()) | curvas.index.to_series().diff().ne(1)
).cumsum()

curvas = (
    curvas.groupby("GRUPO")
    .agg(PK_inicio=("PK", "first"), PK_fin=("PK", "last"),
         RADIO=("R_abs", "first"), V=("V_max_kmh", "first"))
    .reset_index(drop=True)
)

menor = curvas.loc[curvas["RADIO"].idxmin()]
mayor = curvas.loc[curvas["RADIO"].idxmax()]

curvas = curvas.sort_values("RADIO").reset_index(drop=True)
n = len(curvas)

if n % 2:
    centro = curvas.iloc[n // 2]
    R_mediana, V_mediana = centro["RADIO"], centro["V"]
    detalle = f"Curva central: R = {R_mediana:.0f} m | V = {V_mediana:.2f} km/h"
else:
    centrales = curvas.iloc[n // 2 - 1:n // 2 + 1]
    R1, R2 = centrales["RADIO"].iloc[0], centrales["RADIO"].iloc[1]
    V1, V2 = centrales["V"].iloc[0], centrales["V"].iloc[1]
    R_mediana, V_mediana = (R1 + R2) / 2, (V1 + V2) / 2
    detalle = (
        f"R: ({R1:.0f} + {R2:.0f}) / 2 = {R_mediana:.2f} m | "
        f"V: ({V1:.2f} + {V2:.2f}) / 2 = {V_mediana:.2f} km/h"
    )

st.header("Resumen de curvas")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Curvas analizadas", f"{n}", border=True)
m2.metric(f"Radio menor | V = {menor['V']:.2f} km/h", f"{menor['RADIO']:.0f} m", border=True)
m3.metric(f"Radio mayor | V = {mayor['V']:.2f} km/h", f"{mayor['RADIO']:.0f} m", border=True)
m4.metric(f"Mediana del radio | V = {V_mediana:.2f} km/h", f"{R_mediana:.2f} m", border=True)
st.caption(
    f"Radio menor: PK {menor['PK_inicio']} - {menor['PK_fin']} | "
    f"Radio mayor: PK {mayor['PK_inicio']} - {mayor['PK_fin']} | Mediana: {detalle}"
)

# ============================================================
# 8. PERFIL Y CLASIFICACIÓN
# ============================================================

# Tangente = 0; curva derecha/izquierda = signo del radio
df["V_grafica"] = 0.0
df.loc[es_curva, "V_grafica"] = np.sign(df.loc[es_curva, "RADIO"]) * df.loc[es_curva, "V_max_kmh"]

df["CLASE"] = "Tangente"
df.loc[curva_cerrada, "CLASE"] = "Curva cerrada"
df.loc[curva_media, "CLASE"] = "Curva media"
df.loc[curva_suave, "CLASE"] = "Curva suave"

resultado = df[["PK", "SEGMENTO", "RADIO", "V_teorica_kmh", "V_max_kmh", "CLASE"]].copy()
resultado[["V_teorica_kmh", "V_max_kmh"]] = resultado[["V_teorica_kmh", "V_max_kmh"]].round(2)

tab_perfil, tab_radio, tab_tabla, tab_modelo = st.tabs([
    "🛤️ Perfil de curvas y tangentes",
    "📉 Velocidades en el radio menor",
    "📋 Tabla de resultados",
    "📐 Modelo matemático"
])

# ============================================================
# 9. GRÁFICA DEL PERFIL
# ============================================================

with tab_perfil:
    custom = np.column_stack((
        df["PK"].astype(str), df["SEGMENTO"], df["RADIO"].fillna(0),
        df["V_teorica_kmh"].fillna(V_limite), df["V_max_kmh"]
    ))
    hover = (
        "<b>PK:</b> %{customdata[0]}<br>"
        "<b>Segmento:</b> %{customdata[1]}<br>"
        "<b>Radio:</b> %{customdata[2]:.0f} m<br>"
        "<b>V teórica:</b> %{customdata[3]:.2f} km/h<br>"
        "<b>V permitida:</b> %{customdata[4]:.2f} km/h"
        "<extra></extra>"
    )

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["PK_km"], y=df["V_grafica"], mode="lines",
        line=dict(color=GRIS, width=3), name="Tangente",
        customdata=custom, hovertemplate=hover
    ))

    def agregar_curvas(filtro, nombre, color):
        indices = np.where(filtro)[0]
        if len(indices) == 0:
            return
        grupos = np.split(indices, np.where(np.diff(indices) != 1)[0] + 1)
        for i, grupo in enumerate(grupos):
            inicio = max(grupo[0] - 1, 0)
            fin = min(grupo[-1] + 1, len(df) - 1)
            fig.add_trace(go.Scatter(
                x=df["PK_km"].iloc[inicio:fin + 1], y=df["V_grafica"].iloc[inicio:fin + 1],
                mode="lines", line=dict(color=color, width=5),
                name=nombre, legendgroup=nombre, showlegend=(i == 0),
                customdata=custom[inicio:fin + 1], hovertemplate=hover
            ))

    # Las etiquetas se construyen con los límites vigentes de la clasificación
    agregar_curvas(curva_cerrada, f"Curva cerrada ≤ {R_cerrada:.0f} m", GUINDA)
    agregar_curvas(curva_media, f"Curva media {R_cerrada:.0f} - {R_media:.0f} m", "#E08A2E")
    agregar_curvas(curva_suave, f"Curva suave > {R_media:.0f} m", AZUL)

    PK_inicio = np.floor(df["PK_km"].min())
    PK_final = np.ceil(df["PK_km"].max())
    if PK_final <= PK_inicio:
        PK_final = PK_inicio + 1

    botones = [dict(label="TODO", method="relayout",
                    args=[{"xaxis.range": [PK_inicio, PK_final], "xaxis.dtick": 10}])]
    for inicio in np.arange(PK_inicio, PK_final, ventana):
        fin = min(inicio + ventana, PK_final)
        botones.append(dict(label=f"{inicio:.0f}-{fin:.0f}", method="relayout",
                            args=[{"xaxis.range": [inicio, fin], "xaxis.dtick": 2}]))

    y_tope = 1.07 * max(V_limite, float(df["V_max_kmh"].max()))
    fig.update_layout(
        title=dict(text="Perfil de curvas y tangentes", x=0.5, font_color=GUINDA),
        xaxis=dict(title="Punto kilométrico [km]",
                   range=[PK_inicio, min(PK_inicio + ventana, PK_final)], dtick=2, showgrid=True),
        yaxis=dict(title="Velocidad límite por curvatura [km/h]",
                   range=[-y_tope, y_tope], dtick=50, showgrid=True),
        template="plotly_white", hovermode="closest", height=720,
        updatemenus=[dict(type="buttons", direction="right", x=0.5, xanchor="center",
                          y=1.13, yanchor="bottom", buttons=botones)],
        legend=dict(orientation="h", x=0.5, xanchor="center", y=-0.18),
        margin=dict(l=90, r=30, t=150, b=140)
    )
    fig.add_hline(y=0, line_width=1, line_dash="dash")
    st.plotly_chart(fig, width="stretch")
    st.caption(
        "Signo positivo y negativo: curva a la derecha o a la izquierda según el signo del radio. "
        "Tangente = 0."
    )

# ============================================================
# 10. VELOCIDADES MÁXIMA, MÍNIMA Y DE EQUILIBRIO - RADIO MENOR
# ============================================================

with tab_radio:
    R_min = menor["RADIO"]
    PK_ini, PK_fin = menor["PK_inicio"], menor["PK_fin"]
    peralte = np.linspace(0, peralte_max, 500)

    V_max = 3.6 * np.sqrt(R_min * (gamma_ins + g * peralte / d))
    V_min = 3.6 * np.sqrt(R_min * np.maximum(0, gamma_exc + g * peralte / d))
    V_equilibrio = 3.6 * np.sqrt(R_min * g * peralte / d)

    fig2 = go.Figure()
    for velocidad, nombre, color in [
        (V_max, "Velocidad máxima", GUINDA),
        (V_min, "Velocidad mínima", AZUL),
        (V_equilibrio, "Velocidad de equilibrio", GRIS)
    ]:
        fig2.add_trace(go.Scatter(
            x=peralte, y=velocidad, mode="lines", name=nombre,
            line=dict(color=color, width=3),
            hovertemplate="Peralte: %{x:.1f} mm<br>Velocidad: %{y:.2f} km/h<extra></extra>"
        ))
    fig2.add_vline(x=h, line_dash="dash", line_color="gray",
                   annotation_text=f"Peralte actual: {h} mm")
    fig2.update_layout(
        title=dict(text=(f"Velocidades de circulación en curva | R = {R_min:.0f} m"
                         f"<br><sup>PK {PK_ini} - {PK_fin}</sup>"), font_color=GUINDA),
        xaxis_title="Peralte [mm]", yaxis_title="Velocidad [km/h]",
        template="plotly_white", hovermode="x unified", height=600,
        legend=dict(orientation="h", y=-0.2)
    )
    st.plotly_chart(fig2, width="stretch")

    c1, c2, c3 = st.columns(3)
    c1.metric("V máxima con el peralte actual", f"{3.6 * np.sqrt(R_min * (gamma_ins + g * h / d)):.2f} km/h", border=True)
    c2.metric("V mínima con el peralte actual",
              f"{3.6 * np.sqrt(R_min * max(0.0, gamma_exc + g * h / d)):.2f} km/h", border=True)
    c3.metric("V de equilibrio con el peralte actual", f"{3.6 * np.sqrt(R_min * g * h / d):.2f} km/h", border=True)

# ============================================================
# 11. TABLA Y DESCARGA
# ============================================================

with tab_tabla:
    st.subheader("Modelo de velocidad - curvas y tangentes")
    st.caption(f"Peralte: {h} mm | γsc: {gamma_sc} m/s² | V límite: {V_limite:.0f} km/h")
    st.dataframe(resultado, width="stretch", hide_index=True, height=520)
    st.download_button(
        "Descargar resultados CSV",
        resultado.to_csv(index=False).encode("utf-8-sig"),
        file_name="velocidad_curvas_tangentes.csv", mime="text/csv", type="primary"
    )
    st.markdown("#### Curvas físicas (una fila por curva)")
    st.dataframe(curvas.round(2), width="stretch", hide_index=True)

# ============================================================
# 12. MODELO MATEMÁTICO
# ============================================================

with tab_modelo:
    st.subheader("Ecuaciones implementadas")
    st.latex(r"V = 3.6\sqrt{R\left(\gamma_{sc} + \frac{g\,h}{d}\right)} \quad [\mathrm{km/h}],\; R\,[\mathrm{m}],\; h,\,d\,[\mathrm{mm}]")
    st.latex(r"V_{perm} = \min\left(V,\; V_{lim}\right) \text{ en curvas;} \quad V_{perm} = V_{lim} \text{ en tangentes}")
    st.latex(r"V_{max} = 3.6\sqrt{R\left(\gamma_{ins} + \frac{g\,h}{d}\right)} \qquad V_{min} = 3.6\sqrt{R\,\max\left(0,\; \gamma_{exc} + \frac{g\,h}{d}\right)} \qquad V_{eq} = 3.6\sqrt{\frac{R\,g\,h}{d}}")
    st.markdown(
        "- El término g·h/d aproxima la componente de la gravedad aportada por el peralte "
        "(pequeño ángulo: sen θ ≈ h/d).\n"
        "- Cada curva física se agrupa por filas consecutivas con el mismo radio.\n"
        "- La mediana del radio se calcula sobre las curvas físicas, no sobre las filas del archivo."
    )
