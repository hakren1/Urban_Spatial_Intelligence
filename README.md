# 🏙️ Urban Spatial Intelligence: Land-Cover Transition & Urban Sprawl (2015–2025)

End-to-end geospatial data science pipeline quantifying ten years of urban expansion and land-cover dynamics in **Campinas, SP (Brazil)** using **Google Earth Engine (GEE)**, **Python**, **QGIS**, and **Streamlit**.

![Campinas Urban Expansion Map](outputs/figures/fig2_campinas_urban_map.jpg)

## 📊 Key Results (2015–2025)

| Land-Cover Class | 2015 (ha) | 2025 (ha) | Net Change (ha) | Dynamics |
| :--- | ---: | ---: | ---: | :--- |
| **Urban / Built-up** | 23,527.2 | 28,346.6 | **+4,819.4 ha** | **+20.5%** expansion |
| **Dense Vegetation / Forest** | 5,829.9 | 10,302.8 | **+4,472.9 ha** | Secondary regeneration & peri-urban greening |
| **Agriculture / Pasture / Bare Soil** | 50,390.3 | 40,565.8 | **-9,824.5 ha** | Primary source (**98.4%**) of urban conversion |
| **Water Bodies** | 508.4 | 1,040.6 | **+532.2 ha** | Dry-season surface water variation |

* **Model Validation:** Random Forest classifier (150 trees) trained on pure 30 m stratified samples achieved **89.05% Overall Accuracy** and **0.854 Kappa Index**.
* **Drivers of Urbanization:** **4,741.4 ha (98.4%)** of new urban footprints replaced agricultural/pasture lands along major growth corridors (Viracopos–Ouro Verde and Barão Geraldo–Unicamp), while only **59.8 ha (1.2%)** encroached upon dense forest patches.

## 🛠️ Tech Stack & Architecture
* **Cloud Remote Sensing (`Scripts/02_classification_rf_campinas.js`):** Landsat 8/9 Collection 2 Level-2 dry-season median composites, spectral indices (`NDVI`, `NDBI`, `MNDWI`, `BSI`), Land Surface Temperature (`LST`), and Random Forest classification projected to **SIRGAS 2000 / UTM Zone 23S (`EPSG:31983`)**.
* **Spatial Analytics (`Scripts/camp.py`):** Pixel-level cross-tabulation transition matrix (`rasterio`, `pandas`) and comparative analytical charts (`matplotlib`).
* **Interactive Dashboard (`app.py`):** Streamlit + Plotly application featuring KPIs, multi-year comparisons, Sankey spatial transition flows, and high-resolution thematic cartography.
* **Cartography (`outputs/figures/fig2_campinas_urban_map.jpg`):** Publication-grade dark-mode thematic layout produced in QGIS (`EPSG:31983`, 300 DPI).

## 🚀 How to Run
```bash
pip install -r requirements.txt
streamlit run app.py