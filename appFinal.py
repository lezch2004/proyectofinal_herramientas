import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.io as pio

# ── Paleta corporativa──────────────────────────────────────
COLOR_PROFIT  = "#2E86AB"   # azul  → ventas altas / profit positivo
COLOR_LOSS    = "#E84855"   # rojo  → pérdidas
COLOR_NEUTRAL = "#888D96"   # naranja → ventas / dato secundario
COLOR_BG      = "#C9CED2"   # gris claro → fondos

# Template global
pio.templates.default = "plotly_white"

# ── Configuración de página ──────────────────────────────────────────────────
st.set_page_config(
    page_title="Superstore Dashboard",
    page_icon="📦",
    layout="wide",
)

# ── Estilos CSS personalizados ───────────────────────────────────────────────
st.markdown("""
<style>
span[data-baseweb="tag"] {
    background-color: #2E86AB !important;
    color: white !important;
}
</style>
""", unsafe_allow_html=True)

# ── Carga de datos ───────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    df = pd.read_csv("superstore.csv", encoding="latin-1")
    df["Order Date"] = pd.to_datetime(df["Order Date"])
    df["Ship Date"]  = pd.to_datetime(df["Ship Date"])
    return df

df = load_data()

# ── Sidebar: filtros ─────────────────────────────────────────────────────────
st.sidebar.header("🔎 Filtros")

# Rango de fechas
date_min = df["Order Date"].min().date()
date_max = df["Order Date"].max().date()
st.sidebar.markdown("**Rango de fechas**")
start_date = st.sidebar.date_input("Desde", value=date_min, min_value=date_min, max_value=date_max)
end_date   = st.sidebar.date_input("Hasta", value=date_max, min_value=date_min, max_value=date_max)

if start_date > end_date:
    st.sidebar.error("'Desde' debe ser anterior a 'Hasta'.")
    st.stop()

# Filtros múltiples
selected_regions    = st.sidebar.multiselect(
    "Región", sorted(df["Region"].unique()), default=sorted(df["Region"].unique())
)
selected_categories = st.sidebar.multiselect(
    "Categoría", sorted(df["Category"].unique()), default=sorted(df["Category"].unique())
)


# ── Aplicar filtros ──────────────────────────────────────────────────────────
filtered_df = df[
    (df["Order Date"].dt.date >= start_date) &
    (df["Order Date"].dt.date <= end_date) &
    (df["Region"].isin(selected_regions)) &
    (df["Category"].isin(selected_categories)) 
]

if filtered_df.empty:
    st.warning("No hay datos para la selección actual. Ajusta los filtros.")
    st.stop()

# ── Título principal ─────────────────────────────────────────────────────────
st.title("📦 Superstore Giant — Rentabilidad vs. Descuentos")
st.caption("¿En qué áreas y productos los descuentos están comprometiendo la rentabilidad?")
st.divider()

# ── Sección 1: KPIs ──────────────────────────────────────────────────────────
st.subheader("📊 Indicadores Clave")

total_sales   = filtered_df["Sales"].sum()
total_profit  = filtered_df["Profit"].sum()
margin        = (total_profit / total_sales * 100) if total_sales else 0
total_orders  = filtered_df["Order ID"].nunique()
avg_discount  = filtered_df["Discount"].mean() * 100

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("💰 Total Ventas",       f"${total_sales:,.0f}")
col2.metric("📈 Total Ganancias",       f"${total_profit:,.0f}")
col3.metric("📉 Margen Promedio",    f"{margin:.1f}%")
col4.metric("🛒 Órdenes Únicas",     f"{total_orders:,}")
col5.metric("🏷️ Descuento Promedio", f"{avg_discount:.1f}%")

st.info(
    "Un margen bajo con descuento alto es la señal de alerta central del análisis. "
)
st.divider()

tab1, tab2, tab3, tab4, tab5 = st.tabs(["Análisis Descuentos", "Análisis Regional", "Estrategia de Precios", "Análisis Categorías", "Vista General del País"])


with tab1:
    # -- Sección 2: Análisis Descuento --------------------------------------------
    st.subheader("Los beneficios de los descuentos son negativos a partir del 20%")

    filtered_df["Discount Range"] = pd.cut(
        filtered_df["Discount"],
        bins=[0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8],
        labels=[
            "0-10%",
            "10-20%",
            "20-30%",
            "30-40%",
            "40-50%",
            "50-60%",
            "60-70%",
            "70-80%"
        ],
        include_lowest=True
    )

    discount_df = (
        filtered_df
        .groupby("Discount Range", observed=False)[["Sales", "Profit"]]
        .sum()
        .reset_index()
    )

    fig_discount = px.bar(
        discount_df,
        x="Discount Range",
        y=["Sales", "Profit"],
        barmode="group",
        title="Distribución de Ventas y Ganancias por Rango de Descuento",
        color_discrete_sequence=[COLOR_NEUTRAL, COLOR_PROFIT],
        labels={
            "Discount Range": "Rango de Descuento",
            "value": "Monto ($)",
            "variable": "Indicador",
            "Sales": "Ventas",
            "Profit": "Ganancias"
        }
    )

    fig_discount.add_annotation(
        x=5,  
        y=discount_df["Sales"].max()-discount_df["Sales"].median(), 
        text="A partir del 20% de descuento, la estrategia de venta no es rentable.",
        showarrow=False,
        font=dict(size=12, color=COLOR_PROFIT, family="Arial Black") 
    )
    fig_discount.for_each_trace(
        lambda t: t.update(
            name="Ventas" if t.name == "Sales" else "Ganancias"
        )
    )
        
    fig_discount.update_layout(
        xaxis = dict(showgrid=False),  # sin cuadriculas vertical
            yaxis = dict(showgrid=False), # sin cuadricula horizontal
            legend=dict(
                title=None
            )
    )

    st.plotly_chart(fig_discount, use_container_width=True)

    st.markdown(
        "> **Hallazgo:** El volumen de ventas es considerablemente menor y las ganancias son negativas con descuentos altos."
    )
    st.divider()

with tab2:
    # ── Sección 3: Análisis Regional ─────────────────────────────────────────────
    st.subheader("El Oeste lidera en ventas, pero el Sur sacrifica rentabilidad con descuentos")

    region_df = (
        filtered_df
        .groupby("Region")[["Sales", "Profit"]]
        .sum()
        .reset_index()
    )

    fig1 = px.bar(
        region_df,
        x="Region",
        y=["Sales", "Profit"],
        barmode="group",
        title="Ventas vs. Profit por Región",
        color_discrete_map={"Sales": COLOR_NEUTRAL, "Profit": COLOR_PROFIT},
        labels={"value": "USD", "variable": "Indicador"}
    )

    fig1.for_each_trace(
            lambda t: t.update(
                name="Ventas" if t.name == "Sales" else "Ganancias"
            )
        )
            
    fig1.update_layout(
        xaxis = dict(showgrid=False),  # sin cuadriculas vertical
            yaxis = dict(showgrid=False), # sin cuadricula horizontal
            legend=dict(
                title=None
            )
    )

    fig1.update_layout(legend_title_text="Indicador")
    st.plotly_chart(fig1, use_container_width=True)

    st.markdown(
        "> **Hallazgo:** Identifica las regiones donde la brecha entre ventas y ganacia es mayor — "
        "esas son las zonas donde los descuentos probablemente están erosionando el margen."
    )
    st.divider()

with tab3: 
    # ── Sección 3: Tendencia Temporal ────────────────────────────────────────────
    st.subheader("Las ventas crecen año a año, pero las ganancias no siguen el mismo ritmo")

    monthly_df = (
        filtered_df
        .resample("ME", on="Order Date")[["Sales", "Profit"]]
        .sum()
        .reset_index()
    )

    fig2 = px.line(
        monthly_df,
        x="Order Date",
        y=["Sales", "Profit"],
        markers=True,
        title="Evolución Mensual de Ventas y Ganancia",
        color_discrete_map={"Sales": COLOR_NEUTRAL, "Profit": COLOR_PROFIT},
        labels={"Order Date": "Mes", "value": "USD", "variable": "Indicador"}
    )

    fig2.for_each_trace(
            lambda t: t.update(
                name="Ventas" if t.name == "Sales" else "Ganancias"
            )
        )
            
    fig2.update_layout(
        xaxis = dict(showgrid=False),  # sin cuadriculas vertical
            yaxis = dict(showgrid=False), # sin cuadricula horizontal
            legend=dict(
                title=None
            )
    )

    fig2.update_layout(hovermode="x unified", legend_title_text="Indicador")
    st.plotly_chart(fig2, use_container_width=True)

    st.markdown(
        "> **Hallazgo:** Estancamiento de las ganancias frente a un volumen de ventas que ha aumentado consistentemente. "
    )
    st.divider()

with tab4:
    # ── Sección 4: Categoría y Subcategoría ──────────────────────────────────────
    st.subheader("Las categorías capturan el mismo volumen de ventas, pero furniture genera las mayores pérdidas.")

    category_sales = (
        filtered_df
        .groupby("Category")["Sales"]
        .sum()
        .reset_index()
        .sort_values(by="Sales", ascending=False)
    )

    fig_category = px.bar(
        category_sales,
        x="Category",
        y="Sales",
        color="Category",
        title="Volumen de Ventas por Categoría",
        color_discrete_sequence=[COLOR_NEUTRAL, COLOR_PROFIT],
        labels={
            "Category": "Categoría",
            "Sales": "Ventas ($)"
        }
    )

    fig_category.update_layout(
        xaxis=dict(showgrid=False),
        yaxis=dict(showgrid=False),
        legend_title=None
    )

    st.plotly_chart(fig_category, use_container_width=True)

    subcat_profit = (
        filtered_df
        .groupby("Sub-Category")["Profit"]
        .sum()
        .reset_index()
        .sort_values("Profit", ascending=True)
    )

    subcat_profit["color"] = subcat_profit["Profit"].apply(
        lambda x: COLOR_NEUTRAL if x > 0 else COLOR_PROFIT
    )
    fig4 = px.bar(
        subcat_profit,
        x="Profit",
        y="Sub-Category",
        orientation="h",
        title="Profit por Subcategoría (Top y Bottom)",
        color="color",
        color_discrete_map="identity",
        labels={"Profit": "USD", "Sub-Category": "Subcategoría"}
    )

    fig4.add_vline(x=0, line_dash="dash", line_color="black")
    fig4.update_layout(showlegend=False)
    st.plotly_chart(fig4, use_container_width=True)

    st.markdown(
        "> **Hallazgo:** Las subcategorías en azul son las candidatas a revisar su política de precios "
        "o descuentos. Un alto volumen de ventas con ganancias negativas indica un problema estructural en Furniture"
    )
    st.divider()

with tab5:
    col_left, col_right = st.columns(2)

    with col_left:
        # ── Sección 6: Análisis Geográfico ───────────────────────────────────────────
        st.subheader("Texas y Pennsylvania concentran las mayores pérdidas del país")

        US_STATE_ABBREV = {
            "Alabama": "AL", "Arizona": "AZ", "Arkansas": "AR", "California": "CA",
            "Colorado": "CO", "Connecticut": "CT", "Delaware": "DE", "Florida": "FL",
            "Georgia": "GA", "Idaho": "ID", "Illinois": "IL", "Indiana": "IN",
            "Iowa": "IA", "Kansas": "KS", "Kentucky": "KY", "Louisiana": "LA",
            "Maine": "ME", "Maryland": "MD", "Massachusetts": "MA", "Michigan": "MI",
            "Minnesota": "MN", "Mississippi": "MS", "Missouri": "MO", "Montana": "MT",
            "Nebraska": "NE", "Nevada": "NV", "New Hampshire": "NH", "New Jersey": "NJ",
            "New Mexico": "NM", "New York": "NY", "North Carolina": "NC",
            "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK", "Oregon": "OR",
            "Pennsylvania": "PA", "Rhode Island": "RI", "South Carolina": "SC",
            "South Dakota": "SD", "Tennessee": "TN", "Texas": "TX", "Utah": "UT",
            "Vermont": "VT", "Virginia": "VA", "Washington": "WA",
            "West Virginia": "WV", "Wisconsin": "WI", "Wyoming": "WY",
        }

        state_df = (
            filtered_df
            .groupby("State")
            .agg({
                "Sales": "sum",
                "Profit": "sum",
                "Discount": "mean"
            })
            .reset_index()
        )
        state_df["code"] = state_df["State"].map(US_STATE_ABBREV)
        state_df["Avg Discount (%)"] = state_df["Discount"] * 100

        fig7 = px.choropleth(
            state_df,
            locations="code",
            locationmode="USA-states",
            color="Profit",
            scope="usa",
            color_continuous_scale=[COLOR_PROFIT, COLOR_BG, COLOR_NEUTRAL],
            color_continuous_midpoint=0,
            hover_name="State",
            hover_data={"Sales": ":$,.0f", "Profit": ":$,.0f", "Avg Discount (%)": ":.1f", "code": False},
            labels={"Profit": "Profit (USD)"},
            title="Ganacias por Estado"
        )
        fig7.update_layout(paper_bgcolor="white")
        st.plotly_chart(fig7, use_container_width=True)

    with col_right:
        st.subheader("Top 10 Estados con Mayor Descuento Promedio")

        discount_states = (
            filtered_df
            .groupby("State")["Discount"]
            .mean()
            .reset_index()
        )

        # convertir a porcentaje
        discount_states["Discount"] = discount_states["Discount"] * 100

        # top 10
        discount_states = (
            discount_states
            .sort_values(by="Discount", ascending=False)
            .head(10)
        )

        fig_discount_states = px.bar(
            discount_states,
            x="Discount",
            y="State",
            orientation="h",
            color="Discount",
            color_continuous_scale=[COLOR_PROFIT, COLOR_BG],
            color_continuous_midpoint=0,
            title="Top 10 Estados con Mayor Descuento Promedio",
            labels={
                "Discount": "Descuento Promedio (%)",
                "State": "Estado"
            }
        )

        fig_discount_states.update_layout(
            yaxis=dict(categoryorder="total ascending"),
            xaxis=dict(showgrid=False),
            yaxis_showgrid=False,
            coloraxis_showscale=False
        )

        st.plotly_chart(fig_discount_states, use_container_width=True)

    st.markdown(
        "> **Hallazgo:** Los estados en azul son mercados donde el negocio opera en pérdida y son los estados con mayor descuento promedio. "
    )
    st.divider()
