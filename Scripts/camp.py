import os
import numpy as np
import pandas as pd
import rasterio
import matplotlib.pyplot as plt

os.makedirs("outputs/figures", exist_ok=True)
os.makedirs("data/processed", exist_ok=True)

# Caminhos dos GeoTIFFs exportados do GEE (EPSG:31983 - 30m)
path_2015 = "data/rasters/Campinas_LandCover_2015_UTM23S.tif"
path_2025 = "data/rasters/Campinas_LandCover_2025_UTM23S.tif"

with rasterio.open(path_2015) as src15, rasterio.open(path_2025) as src25:
    lc15 = src15.read(1)
    lc25 = src25.read(1)
    pixel_area_ha = (abs(src15.transform.a) * abs(src15.transform.e)) / 10000.0

# Máscara válida (classes 1 a 4)
valid = (lc15 >= 1) & (lc15 <= 4) & (lc25 >= 1) & (lc25 <= 4)
c15 = lc15[valid]
c25 = lc25[valid]

labels = {1: "Urbano", 2: "Vegetação Densa", 3: "Agricultura / Solo", 4: "Água"}

# Matriz de Transição em Hectares
matrix_ha = pd.crosstab(
    pd.Series(c15).map(labels),
    pd.Series(c25).map(labels),
    rownames=["2015"],
    colnames=["2025"]
) * pixel_area_ha

order = ["Urbano", "Vegetação Densa", "Agricultura / Solo", "Água"]
matrix_ha = matrix_ha.reindex(index=order, columns=order, fill_value=0.0).round(1)
matrix_ha.to_csv("data/processed/campinas_transition_matrix_ha.csv")
print("=== MATRIZ DE TRANSIÇÃO 2015 -> 2025 (ha) ===")
print(matrix_ha)

# Gráfico Comparativo 2015 vs 2025 + Origem da Expansão Urbana
area_15 = matrix_ha.sum(axis=1)
area_25 = matrix_ha.sum(axis=0)
urban_gains = matrix_ha["Urbano"].drop("Urbano")

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2), dpi=300)
fig.patch.set_facecolor("#0f172a")

for ax in (ax1, ax2):
    ax.set_facecolor("#1e293b")
    ax.tick_params(colors="#e2e8f0")
    for spine in ax.spines.values():
        spine.set_color("#334155")

x = np.arange(len(order))
w = 0.36
ax1.bar(x - w/2, area_15.values, w, label="2015", color="#64748b")
ax1.bar(x + w/2, area_25.values, w, label="2025", color="#38bdf8")
ax1.set_xticks(x)
ax1.set_xticklabels(order, rotation=15, color="#f8fafc")
ax1.set_ylabel("Área (hectares)", color="#f8fafc")
ax1.set_title("Cobertura do Solo em Campinas (2015 vs 2025)", color="#f8fafc", fontweight="bold")
ax1.legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#f8fafc")

colors_gain = ["#15803d", "#eab308", "#2563eb"]
bars = ax2.bar(urban_gains.index, urban_gains.values, color=colors_gain, width=0.5)
ax2.set_ylabel("Área Convertida para Urbano (ha)", color="#f8fafc")
ax2.set_title("Origem da Expansão Urbana (2015–2025)", color="#f8fafc", fontweight="bold")
ax2.tick_params(axis="x", rotation=15)

for bar in bars:
    h = bar.get_height()
    ax2.text(bar.get_x() + bar.get_width()/2, h + (h*0.02), f"{h:,.0f} ha",
             ha="center", va="bottom", color="#f8fafc", fontsize=9, fontweight="bold")

plt.tight_layout()
plt.savefig("outputs/figures/fig1_campinas_urban_transition.png", dpi=300)
print("Figura salva em outputs/figures/fig1_campinas_urban_transition.png")