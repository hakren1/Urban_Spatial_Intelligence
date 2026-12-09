import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

st.set_page_config(
    page_title="Urban Spatial Intelligence | Campinas (2015–2025)",
    page_icon="🏙️",
    layout="wide"
)

st.title("🏙️ Urban Spatial Intelligence: Land-Cover Transition (2015–2025)")
st.markdown("**Área de Estudo:** Campinas, SP (`IBGE: 3509502` | `SIRGAS 2000 / UTM Zone 23S - EPSG:31983`)  \n"
            "**Metodologia:** Landsat 8/9 C2 L2 (Óptico + Termal LST + NDVI/NDBI/MNDWI/BSI) • Random Forest (`Acurácia: 89,05%` | `Kappa: 0,854`)")

# Carrega matriz gerada pelo pipeline Python
matrix_path = Path("data/processed/campinas_transition_matrix_ha.csv")
df_matrix = pd.read_csv(matrix_path, index_col=0)

area_2015 = df_matrix.sum(axis=1)
area_2025 = df_matrix.sum(axis=0)
expansao_urbana = df_matrix["Urbano"].drop("Urbano").sum()
pct_agro_urbano = (df_matrix.loc["Agricultura / Solo", "Urbano"] / expansao_urbana) * 100

# KPIs Principais
col1, col2, col3, col4 = st.columns(4)
col1.metric("Mancha Urbana (2025)", f"{area_2025['Urbano']:,.1f} ha", f"+{expansao_urbana:,.1f} ha (+20,5%)")
col2.metric("Conversão Agro → Urbano", f"{df_matrix.loc['Agricultura / Solo', 'Urbano']:,.1f} ha", f"{pct_agro_urbano:.1f}% da expansão")
col3.metric("Supressão Florestal → Urbano", f"{df_matrix.loc['Vegetação Densa', 'Urbano']:,.1f} ha", "1,2% da expansão")
col4.metric("Acurácia Global (RF)", "89,05%", "Kappa: 0,854")

st.divider()

# Gráficos Interativos (Comparativo + Diagrama de Sankey)
c1, c2 = st.columns(2)

with c1:
    st.subheader("Evolução das Classes de Uso do Solo (ha)")
    df_comp = pd.DataFrame({
        "Classe": df_matrix.index,
        "2015": area_2015.values,
        "2025": area_2025.values
    }).melt(id_vars="Classe", var_name="Ano", value_name="Área (ha)")
    
    fig_bar = px.bar(
        df_comp, x="Classe", y="Área (ha)", color="Ano", barmode="group",
        color_discrete_map={"2015": "#64748b", "2025": "#38bdf8"},
        template="plotly_dark"
    )
    st.plotly_chart(fig_bar, use_container_width=True)

with c2:
    st.subheader("Fluxo de Transição Espacial (2015 → 2025)")
    classes = list(df_matrix.index)
    sources, targets, values = [], [], []
    for i, src in enumerate(classes):
        for j, tgt in enumerate(classes):
            val = df_matrix.loc[src, tgt]
            if val > 0:
                sources.append(i)
                targets.append(j + len(classes))
                values.append(val)

    fig_sankey = go.Figure(data=[go.Sankey(
        node=dict(
            pad=15, thickness=20,
            label=[f"{c} (2015)" for c in classes] + [f"{c} (2025)" for c in classes],
            color=["#ef4444", "#15803d", "#eab308", "#2563eb"] * 2
        ),
        link=dict(source=sources, target=targets, value=values)
    )])
    fig_sankey.update_layout(template="plotly_dark", margin=dict(l=10, r=10, t=20, b=20))
    st.plotly_chart(fig_sankey, use_container_width=True)

# Tabela da Matriz de Transição e Mapa Cartográfico Final
st.subheader("Matriz de Transição Completa (hectares)")
st.dataframe(df_matrix.style.format("{:,.1f}"), use_container_width=True)

map_path = Path("outputs/figures/fig2_campinas_urban_map.jpg")
if map_path.exists():
    st.subheader("Cartografia Temática de Expansão Urbana (QGIS - EPSG:31983)")
    st.image(str(map_path), width="stretch")