# ============================================================
# LABORATORIO CIENTÍFICO FERROVIARIO | TGV DUPLEX
# MODELO DE TRACCIÓN - RESISTENCIA
# ============================================================

import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.optimize import brentq
from pathlib import Path

ASSETS = Path(__file__).parent / "assets"

# ============================================================
# 1. CONFIGURACIÓN
# ============================================================

st.set_page_config(
    page_title="Laboratorio Científico Ferroviario",
    layout="wide"
)

# Identidad institucional: guinda IPN (Pantone 222 C, #6C1D45)
GUINDA = "#6C1D45"
GRIS = "#58595B"
AZUL = "#2EA3D6"  # azul del logotipo UPIIP
st.markdown(
    f"""<style>
    h1, h2, h3, h4 {{ color: {GUINDA} !important; }}
    [data-testid="stMetricValue"] {{ color: {GUINDA}; font-size: 1.55rem; }}
    [data-testid="stMetric"] {{
        border-left: 6px solid {GUINDA} !important;
        background: linear-gradient(135deg, #FFFFFF 0%, #F7EFF3 100%);
        box-shadow: 0 2px 8px rgba(108, 29, 69, 0.10);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }}
    [data-testid="stMetric"]:hover {{
        transform: translateY(-3px);
        box-shadow: 0 8px 20px rgba(108, 29, 69, 0.22);
    }}
    .stTabs [data-baseweb="tab"] {{ font-weight: 600; }}
    .stTabs [aria-selected="true"] {{ color: {GUINDA} !important; }}
    .franja-ipn {{
        height: 6px; border-radius: 3px; margin: 0.2rem 0 1rem;
        background: linear-gradient(90deg, {GUINDA} 0%, #A33D6E 50%, {GUINDA} 100%);
        background-size: 200% 100%;
        animation: deslizar 6s linear infinite;
    }}
    @keyframes deslizar {{ from {{ background-position: 0% 0; }} to {{ background-position: 200% 0; }} }}
    </style>""",
    unsafe_allow_html=True
)

col_ipn, col_titulo, col_upiip = st.columns([1, 4, 1], vertical_alignment="center")
col_ipn.image(str(ASSETS / "logo_ipn.png"), width="stretch")
col_upiip.image(str(ASSETS / "logo_upiip.png"), width="stretch")

with col_titulo:
    st.title("Laboratorio Científico Ferroviario")
    st.subheader("Experimento 01 | Modelo de tracción y resistencia")
    st.write("Simulación del comportamiento dinámico longitudinal del TGV Duplex.")

st.markdown('<div class="franja-ipn"></div>', unsafe_allow_html=True)

# ============================================================
# 2. PARÁMETROS DE ENTRADA
# ============================================================

st.sidebar.header("Material rodante")

M_t = st.sidebar.number_input("Masa total [t]", 1.0, 1000.0, 424.0)
M_adh_t = st.sidebar.number_input("Masa adherente [t]", 1.0, 1000.0, 424.0)
P_kW = st.sidebar.number_input("Potencia [kW]", 100.0, 20000.0, 8800.0)
phi0 = st.sidebar.number_input("Adherencia inicial", 0.01, 1.0, 0.30)

st.sidebar.header("Coeficientes de Davis")

a = st.sidebar.number_input("Coeficiente a", value=0.637, format="%.5f")
b = st.sidebar.number_input("Coeficiente b", value=0.00755, format="%.5f")
c = st.sidebar.number_input("Coeficiente c", value=0.000126, format="%.6f")

st.sidebar.header("Infraestructura")

R_m = st.sidebar.number_input("Radio de curva [m]", min_value=1.0, value=2000.0)
i_permille = st.sidebar.number_input("Pendiente [‰]", value=10.0)

st.sidebar.header("Simulación")

v_min = st.sidebar.number_input("Velocidad mínima [km/h]", min_value=0.1, value=5.0)
v_max = st.sidebar.number_input("Velocidad máxima [km/h]", min_value=0.2, value=350.0)
n = st.sidebar.slider("Número de puntos", 100, 5000, 2000, 100)

if v_min >= v_max:
    st.error("La velocidad mínima debe ser menor que la máxima.")
    st.stop()

if M_adh_t > M_t:
    st.error("La masa adherente no puede superar la masa total.")
    st.stop()

g = 9.81

# ============================================================
# 3. FUNCIONES MATEMÁTICAS
# ============================================================

def F_pot(v):
    return 3.6 * P_kW / v

def phi(v):
    return phi0 * (0.2155 + 33 / (v + 42))

def F_adh(v):
    return phi(v) * M_adh_t * g

def F_trac(v):
    return np.minimum(F_pot(v), F_adh(v))

def R_davis(v):
    return (a + b*v + c*v**2) * M_t * 0.01

R_curva = (600 / R_m) * M_t * 0.01
R_pend = i_permille * M_t * 0.01

def R_total(v):
    return R_davis(v) + R_curva + R_pend

def F_exc(v):
    return F_trac(v) - R_total(v)

# ============================================================
# 4. CÁLCULO DEL PUNTO DE EQUILIBRIO
# ============================================================

v = np.linspace(v_min, v_max, n)
f = F_exc(v)

indices = np.where(f[:-1] * f[1:] < 0)[0]
raices = list(v[np.isclose(f, 0, atol=1e-9, rtol=0)])

for j in indices:
    raices.append(
        brentq(
            F_exc, v[j], v[j+1],
            xtol=1e-12, rtol=1e-14
        )
    )

raices = sorted(set(round(float(r), 10) for r in raices))
v_eq = max(raices) if raices else None

# ============================================================
# 5. RESULTADOS DEL EQUILIBRIO
# ============================================================

st.header("Resultados de la simulación")

if v_eq is not None:

    F_eq = float(F_trac(v_eq))
    R_eq = float(R_total(v_eq))
    error = F_eq - R_eq

    regimen = (
        "POTENCIA"
        if F_pot(v_eq) < F_adh(v_eq)
        else "ADHERENCIA"
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Velocidad de equilibrio", f"{v_eq:.4f} km/h", border=True)
    col2.metric("Tracción", f"{F_eq:.4f} kN", border=True)
    col3.metric("Resistencia", f"{R_eq:.4f} kN", border=True)
    col4.metric("Régimen", regimen, border=True)

    st.write(f"**Diferencia residual:** {error:.3e} kN")

else:
    st.warning("No se encontró equilibrio en el intervalo analizado.")

# Desglose de resistencias constantes (no dependen de v)
d1, d2, d3 = st.columns(3)
d1.metric("Resistencia por curvatura", f"{R_curva:.3f} kN", border=True)
d2.metric("Resistencia por pendiente", f"{R_pend:.3f} kN", border=True)
d3.metric("Adherencia φ en v mínima", f"{float(phi(v_min)):.4f}", border=True)

# ============================================================
# 6. TABLA DE RESULTADOS
# ============================================================

# Incorporar la velocidad exacta de equilibrio
v_tabla = np.sort(np.append(v, v_eq)) if v_eq is not None else v

tabla = pd.DataFrame({
    "v_km_h": v_tabla,
    "phi": phi(v_tabla),
    "F_pot_kN": F_pot(v_tabla),
    "F_adh_kN": F_adh(v_tabla),
    "F_disp_kN": F_trac(v_tabla),
    "R_Davis_kN": R_davis(v_tabla),
    "R_total_kN": R_total(v_tabla),
    "F_exc_kN": F_exc(v_tabla)
})

# Identificar la fila de equilibrio
tabla["Equilibrio"] = False

if v_eq is not None:
    indice_eq = (tabla["v_km_h"] - v_eq).abs().idxmin()
    tabla.loc[indice_eq, "Equilibrio"] = True

# Estilo de resaltado
def resaltar_equilibrio(fila):
    if fila["Equilibrio"]:
        return [
            "background-color: #FFE066; color: #000000; "
            "font-weight: bold;"
        ] * len(fila)

    return [""] * len(fila)

# Estilo común de las gráficas (solo presentación)
def estilo_figura(fig, titulo, alto=600):
    fig.update_layout(
        title=titulo,
        title_font_color=GUINDA,
        xaxis_title="Velocidad [km/h]",
        yaxis_title="Fuerza [kN]",
        hovermode="x unified",
        template="plotly_white",
        height=alto,
        legend=dict(orientation="h", yanchor="top", y=-0.15, x=0),
        margin=dict(t=70, l=60, r=30, b=120),
        transition=dict(duration=400, easing="cubic-in-out")
    )
    fig.update_xaxes(range=[0, max(400, v_max)])
    return fig

tab_curvas, tab_exc, tab_op, tab_tabla, tab_modelo = st.tabs([
    "📈 Curvas de tracción y resistencia",
    "⚖️ Fuerza excedente",
    "🎯 Punto de operación",
    "📋 Tabla de resultados",
    "📐 Modelo matemático"
])

# ============================================================
# 7. GRÁFICA INTERACTIVA
# ============================================================

with tab_curvas:

    st.subheader("Curvas de tracción y resistencia")

    escala_completa = st.toggle(
        "Mostrar la escala completa del límite por potencia",
        value=False,
        help=(
            "F_pot = 3.6 P / v crece sin límite cuando v → 0. "
            "Por defecto el eje vertical se acota al máximo de la "
            "tracción disponible y de la resistencia para que el "
            "equilibrio sea legible. Solo cambia la vista, no los datos."
        )
    )

    fig = go.Figure()

    # Zona de fuerza excedente entre resistencia total y tracción
    fig.add_trace(go.Scatter(
        x=v, y=R_total(v), mode="lines", line=dict(width=0),
        showlegend=False, hoverinfo="skip"
    ))
    fig.add_trace(go.Scatter(
        x=v, y=np.maximum(F_trac(v), R_total(v)), mode="lines",
        line=dict(width=0), fill="tonexty",
        fillcolor="rgba(108, 29, 69, 0.12)",
        name="Zona de fuerza excedente", hoverinfo="skip"
    ))

    curvas = [
        (F_pot(v), "Límite por potencia", dict(color=GUINDA, dash="dot", width=2)),
        (F_adh(v), "Límite por adherencia", dict(color=GRIS, dash="dash", width=2)),
        (F_trac(v), "Tracción disponible", dict(color=GUINDA, width=4)),
        (R_davis(v), "Resistencia Davis", dict(color=AZUL, width=2)),
        (R_total(v), "Resistencia total", dict(color="#231F20", width=4))
    ]

    for y, nombre, linea in curvas:
        fig.add_trace(go.Scatter(
            x=v,
            y=y,
            mode="lines",
            name=nombre,
            line=linea,
            hovertemplate=(
                f"<b>{nombre}</b>: "
                "%{y:.3f} kN<extra></extra>"
            )
        ))

    if v_eq is not None:

        fig.add_trace(go.Scatter(
            x=[v_eq],
            y=[F_eq],
            mode="markers",
            marker=dict(size=16, color=GUINDA, line=dict(color="white", width=3)),
            name="Punto de equilibrio",
            hovertemplate=(
                "<b>EQUILIBRIO</b><br>"
                f"v = {v_eq:.8f} km/h<br>"
                f"F = {F_eq:.8f} kN<br>"
                f"R = {R_eq:.8f} kN<extra></extra>"
            )
        ))

        fig.add_vline(
            x=v_eq,
            line_dash="dash",
            line_color=GUINDA,
            annotation_text=f"Equilibrio = {v_eq:.2f} km/h",
            annotation_font_color=GUINDA
        )

    estilo_figura(fig, "Curvas de tracción y resistencia | TGV Duplex", 650)

    if escala_completa:
        fig.update_yaxes(rangemode="tozero")
    else:
        y_tope = 1.15 * max(float(np.max(F_trac(v))), float(np.max(R_total(v))))
        fig.update_yaxes(range=[0, y_tope])

    st.plotly_chart(fig, width="stretch")

# ============================================================
# 7b. FUERZA EXCEDENTE
# ============================================================

with tab_exc:

    st.subheader("Fuerza excedente F_exc(v) = F_trac(v) − R_T(v)")

    fe = F_exc(v)
    fig_exc = go.Figure()
    fig_exc.add_trace(go.Scatter(
        x=v, y=np.where(fe >= 0, fe, 0), mode="lines", line=dict(width=0),
        fill="tozeroy", fillcolor="rgba(108, 29, 69, 0.25)",
        name="Excedente para acelerar (F_exc > 0)", hoverinfo="skip"
    ))
    fig_exc.add_trace(go.Scatter(
        x=v, y=np.where(fe < 0, fe, 0), mode="lines", line=dict(width=0),
        fill="tozeroy", fillcolor="rgba(88, 89, 91, 0.30)",
        name="Déficit: la resistencia supera a la tracción (F_exc < 0)",
        hoverinfo="skip"
    ))
    fig_exc.add_trace(go.Scatter(
        x=v, y=fe, mode="lines", name="F_exc",
        line=dict(color=GUINDA, width=3),
        hovertemplate="<b>F_exc</b>: %{y:.3f} kN<extra></extra>"
    ))
    fig_exc.add_hline(y=0, line_color="#231F20", line_width=1)

    if v_eq is not None:
        fig_exc.add_trace(go.Scatter(
            x=[v_eq], y=[0], mode="markers", name="Punto de equilibrio",
            marker=dict(size=16, color=GUINDA, line=dict(color="white", width=3)),
            hovertemplate=f"<b>EQUILIBRIO</b><br>v = {v_eq:.4f} km/h<extra></extra>"
        ))

    estilo_figura(fig_exc, "Fuerza excedente disponible para acelerar", 520)
    st.plotly_chart(fig_exc, width="stretch")

    st.caption(
        "F_exc > 0: existe fuerza para acelerar. F_exc = 0: equilibrio dinámico. "
        "F_exc < 0: las resistencias superan el esfuerzo de tracción disponible."
    )

# ============================================================
# 8. CONSULTA DE VELOCIDAD
# ============================================================

with tab_op:

    st.subheader("Análisis de un punto de operación")

    v_consulta = st.slider(
        "Velocidad de consulta [km/h]",
        float(v_min),
        float(v_max),
        float((v_min + v_max) / 2)
    )

    c1, c2, c3 = st.columns(3)

    c1.metric("Tracción disponible", f"{F_trac(v_consulta):.3f} kN", border=True)
    c2.metric("Resistencia total", f"{R_total(v_consulta):.3f} kN", border=True)
    c3.metric("Esfuerzo excedente", f"{F_exc(v_consulta):.3f} kN", border=True)

    limitante = "potencia" if F_pot(v_consulta) < F_adh(v_consulta) else "adherencia"
    estado = (
        "acelerar" if F_exc(v_consulta) > 0
        else "equilibrio" if F_exc(v_consulta) == 0
        else "desacelerar"
    )
    st.info(
        f"A {v_consulta:.2f} km/h la tracción está limitada por **{limitante}** "
        f"y el balance de fuerzas permite **{estado}**."
    )

    # Comparación de la tracción con el desglose de la resistencia total
    fig_op = go.Figure()
    fig_op.add_trace(go.Bar(
        y=["Tracción disponible"], x=[float(F_trac(v_consulta))],
        orientation="h", name="Tracción disponible", marker_color=GUINDA,
        hovertemplate="%{x:.3f} kN<extra>Tracción</extra>"
    ))
    for valor, nombre, color in [
        (float(R_davis(v_consulta)), "Davis", AZUL),
        (R_curva, "Curvatura", GRIS),
        (R_pend, "Pendiente", "#231F20")
    ]:
        fig_op.add_trace(go.Bar(
            y=["Resistencia total"], x=[valor], orientation="h",
            name=f"Resistencia {nombre}", marker_color=color,
            hovertemplate="%{x:.3f} kN<extra>" + nombre + "</extra>"
        ))
    fig_op.update_layout(
        barmode="stack", template="plotly_white", height=300,
        xaxis_title="Fuerza [kN]",
        legend=dict(orientation="h", yanchor="bottom", y=1.05, x=0),
        margin=dict(t=60, l=20, r=20, b=50),
        transition=dict(duration=400, easing="cubic-in-out")
    )
    st.plotly_chart(fig_op, width="stretch")

# ============================================================
# 9. TABLA Y DESCARGA
# ============================================================

with tab_tabla:

    st.subheader("Tabla de resultados")

    # Tabla completa con resaltado
    tabla_estilizada = (
        tabla.style
        .apply(resaltar_equilibrio, axis=1)
        .format(precision=4, subset=tabla.columns[:-1])
        .hide(subset=["Equilibrio"], axis="columns")
    )

    st.dataframe(
        tabla_estilizada,
        width="stretch",
        hide_index=True,
        height=550,
        column_order=[col for col in tabla.columns if col != "Equilibrio"]
    )

    if v_eq is not None:

        st.markdown("#### Punto de equilibrio")

        fila_equilibrio = tabla.loc[
            tabla["Equilibrio"]
        ].drop(columns=["Equilibrio"])

        st.table(
            fila_equilibrio.style
            .format(precision=4)
            .set_properties(**{
                "background-color": "#FFE066",
                "color": "#000000",
                "font-weight": "bold"
            })
            .hide(axis="index")
        )

        st.caption(
            f"Equilibrio longitudinal: {v_eq:.8f} km/h | "
            f"Tracción: {F_eq:.8f} kN | "
            f"Resistencia: {R_eq:.8f} kN"
        )

    else:
        st.info("No se encontró un punto de equilibrio en el intervalo.")

    st.download_button(
        "Descargar resultados CSV",
        tabla.drop(columns=["Equilibrio"])
             .to_csv(index=False)
             .encode("utf-8-sig"),
        file_name="resultados_tgv_duplex.csv",
        mime="text/csv",
        type="primary"
    )

# ============================================================
# 10. MODELO MATEMÁTICO (documentación de las ecuaciones usadas)
# ============================================================

with tab_modelo:

    st.subheader("Ecuaciones implementadas")

    st.latex(r"F_{pot}(v) = \frac{3.6\,P}{v} \quad [\mathrm{kN}],\; P\,[\mathrm{kW}],\; v\,[\mathrm{km/h}]")
    st.latex(r"\varphi(v) = \varphi_0 \left[0.2155 + \frac{33}{v + 42}\right]")
    st.latex(r"F_{adh}(v) = \varphi(v)\, M_{adh}\, g \quad [\mathrm{kN}],\; M_{adh}\,[\mathrm{t}]")
    st.latex(r"F_{trac}(v) = \min\left[F_{pot}(v),\, F_{adh}(v)\right]")
    st.latex(r"R_D(v) = (a + b\,v + c\,v^2)\, M \cdot 0.01 \quad [\mathrm{kN}]")
    st.latex(r"R_C = \frac{600}{R}\, M \cdot 0.01 \qquad R_P = i\, M \cdot 0.01")
    st.latex(r"R_T(v) = R_D(v) + R_C + R_P \qquad F_{exc}(v) = F_{trac}(v) - R_T(v)")

    st.markdown(
        "- Los coeficientes de Davis, de curvatura y de pendiente están en daN/t; "
        "el factor 0.01 convierte daN a kN.\n"
        "- El equilibrio se obtiene con el método de Brent (`scipy.optimize.brentq`) "
        "en cada cambio de signo de F_exc dentro del intervalo de velocidades.\n"
        "- **Hipótesis de modelación:** masa adherente igual a la masa total (424 t). "
        "Pendiente de justificación técnica; no es un dato del fabricante."
    )
