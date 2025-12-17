#!/usr/bin/env python3
"""
Preparación de Datos para Dashboard Power BI
============================================

Este script prepara todos los datos necesarios para crear un dashboard
interactivo en Power BI mostrando resultados del análisis de exoplanetas.

Genera múltiples tablas CSV listas para importar:
1. Tabla principal de exoplanetas con features
2. Métricas de modelos de regresión (radio y masa)
3. Métricas de modelo de clasificación (existencia)
4. Feature importance SHAP para ambos tipos de modelos
5. Predicciones individuales con probabilidades

Autor: Melinda Duran Michaels
Fecha: Diciembre 2025
"""

import pandas as pd
import numpy as np
import sqlite3
from datetime import datetime
import os

print("="*80)
print("PREPARACIÓN DE DATOS PARA POWER BI")
print("="*80)
print(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

OUTPUT_DIR = 'powerbi_data'
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ============================================================================
# TABLA 1: DATOS PRINCIPALES DE EXOPLANETAS
# ============================================================================

print("\n1. Creando tabla principal de exoplanetas...")
print("-"*80)

conn = sqlite3.connect('exoplanetas_real.db')

query = """
SELECT
    e.pl_name,
    e.pl_rade,
    e.pl_bmasse,
    e.pl_orbper,
    e.pl_orbsmax,
    e.discoverymethod,
    e.disc_year,

    s.st_teff,
    s.st_rad,
    s.st_mass,
    s.st_met,
    s.st_logg,

    sys.sy_dist,
    sys.sy_vmag,
    sys.sy_pnum,
    sys.hostname

FROM exoplanetas e
LEFT JOIN estrellas s ON e.estrella_id = s.estrella_id
LEFT JOIN sistemas_estelares sys ON s.sistema_id = sys.sistema_id
"""

df_main = pd.read_sql_query(query, conn)
conn.close()

# Agregar features derivadas (igual que en el análisis)
df_main['st_luminosity'] = (df_main['st_rad'] ** 2) * ((df_main['st_teff'] / 5778) ** 4)
df_main['st_density'] = df_main['st_mass'] / ((df_main['st_rad'] ** 3) + 1e-10)
df_main['st_mass_rad_ratio'] = df_main['st_mass'] / (df_main['st_rad'] + 1e-10)
df_main['st_mass_x_met'] = df_main['st_mass'] * df_main['st_met']

# Agregar categorías para filtros
df_main['discovery_method_simple'] = df_main['discoverymethod'].apply(
    lambda x: x if x in ['Transit', 'Radial Velocity'] else 'Other'
)

df_main['discovery_decade'] = (df_main['disc_year'] // 10) * 10

# Clasificación de tipo de planeta por tamaño
def classify_planet_type(radius):
    if pd.isna(radius):
        return 'Unknown'
    elif radius < 1.5:
        return 'Earth-like'
    elif radius < 2.0:
        return 'Super-Earth'
    elif radius < 6.0:
        return 'Neptune-like'
    else:
        return 'Jupiter-like'

df_main['planet_type'] = df_main['pl_rade'].apply(classify_planet_type)

# Zona habitable
HZ_inner = np.sqrt(df_main['st_luminosity'] / 1.1)
HZ_outer = np.sqrt(df_main['st_luminosity'] / 0.53)
df_main['in_habitable_zone'] = (
    (df_main['pl_orbsmax'] >= HZ_inner) &
    (df_main['pl_orbsmax'] <= HZ_outer)
).astype(int)

# Clasificación de metalicidad
def classify_metallicity(met):
    if pd.isna(met):
        return 'Unknown'
    elif met < -0.5:
        return 'Metal-poor'
    elif met < 0.0:
        return 'Sub-solar'
    elif met < 0.5:
        return 'Solar-like'
    else:
        return 'Metal-rich'

df_main['metallicity_category'] = df_main['st_met'].apply(classify_metallicity)

# Guardar
output_path = os.path.join(OUTPUT_DIR, '01_exoplanets_main.csv')
df_main.to_csv(output_path, index=False)
print(f"✓ Guardado: {output_path}")
print(f"  Filas: {len(df_main):,}, Columnas: {len(df_main.columns)}")

# ============================================================================
# TABLA 2: MÉTRICAS DE MODELOS DE REGRESIÓN
# ============================================================================

print("\n2. Creando tabla de métricas de regresión...")
print("-"*80)

# Cargar métricas de radio y masa
metrics_rade = pd.read_csv('ml_results/metrics_pl_rade.csv')
metrics_masse = pd.read_csv('ml_results/metrics_pl_bmasse.csv')

# Agregar columna de target
metrics_rade['Target'] = 'Planetary Radius'
metrics_masse['Target'] = 'Planetary Mass'

# Combinar
df_regression_metrics = pd.concat([metrics_rade, metrics_masse], ignore_index=True)

# Renombrar columnas para Power BI
df_regression_metrics.rename(columns={
    'Modelo': 'Model',
    'R2': 'R_Squared',
    'RMSE': 'RMSE',
    'MAE': 'MAE'
}, inplace=True)

# Agregar categoría de performance
def categorize_performance(r2):
    if r2 < 0.3:
        return 'Poor'
    elif r2 < 0.6:
        return 'Moderate'
    elif r2 < 0.8:
        return 'Good'
    else:
        return 'Excellent'

df_regression_metrics['Performance'] = df_regression_metrics['R_Squared'].apply(categorize_performance)

output_path = os.path.join(OUTPUT_DIR, '02_regression_metrics.csv')
df_regression_metrics.to_csv(output_path, index=False)
print(f"✓ Guardado: {output_path}")
print(f"  Filas: {len(df_regression_metrics):,}")

# ============================================================================
# TABLA 3: MÉTRICAS DE CLASIFICACIÓN
# ============================================================================

print("\n3. Creando tabla de métricas de clasificación...")
print("-"*80)

df_classification = pd.read_csv('classification_results/metrics.csv')

# Renombrar columnas
df_classification.rename(columns={
    'Modelo': 'Model',
    'Accuracy': 'Accuracy',
    'Precision': 'Precision',
    'Recall': 'Recall',
    'F1': 'F1_Score',
    'ROC-AUC': 'ROC_AUC'
}, inplace=True)

# Agregar categoría de performance
df_classification['Performance'] = df_classification['ROC_AUC'].apply(
    lambda x: 'Excellent' if x >= 0.85 else 'Good' if x >= 0.75 else 'Moderate' if x >= 0.65 else 'Poor'
)

output_path = os.path.join(OUTPUT_DIR, '03_classification_metrics.csv')
df_classification.to_csv(output_path, index=False)
print(f"✓ Guardado: {output_path}")
print(f"  Filas: {len(df_classification):,}")

# ============================================================================
# TABLA 4: FEATURE IMPORTANCE (REGRESIÓN)
# ============================================================================

print("\n4. Creando tabla de feature importance (regresión)...")
print("-"*80)

# Cargar SHAP importance para radio y masa
shap_files = [
    ('ml_results/shap_importance_pl_rade_RandomForest.csv', 'Radius', 'RandomForest'),
    ('ml_results/shap_importance_pl_rade_LightGBM.csv', 'Radius', 'LightGBM'),
    ('ml_results/shap_importance_pl_bmasse_RandomForest.csv', 'Mass', 'RandomForest'),
    ('ml_results/shap_importance_pl_bmasse_LightGBM.csv', 'Mass', 'LightGBM'),
]

dfs_shap = []
for file, target, model in shap_files:
    try:
        df = pd.read_csv(file)
        df['Target'] = target
        df['Model'] = model
        df.rename(columns={'mean_abs_shap': 'Importance'}, inplace=True)
        dfs_shap.append(df)
    except FileNotFoundError:
        print(f"  ⚠ Archivo no encontrado: {file}")

df_feature_importance_reg = pd.concat(dfs_shap, ignore_index=True)

# Agregar nombres legibles de features
feature_names_map = {
    'st_rad': 'Stellar Radius',
    'st_met': 'Metallicity',
    'st_logg': 'Surface Gravity',
    'st_teff_x_rad': 'Temp × Radius',
    'st_mass_rad_ratio': 'Mass/Radius Ratio',
    'st_mass': 'Stellar Mass',
    'sy_dist': 'Distance',
    'log_st_mass': 'Log(Mass)',
    'st_mass_x_met': 'Mass × Metallicity',
    'st_density': 'Stellar Density',
    'st_teff': 'Temperature',
    'sy_pnum': 'Num. Planets',
    'st_luminosity': 'Luminosity',
    'method_transit': 'Transit Method',
    'method_rv': 'Radial Velocity',
    'is_multiplanet': 'Multi-planet System'
}

df_feature_importance_reg['Feature_Name'] = df_feature_importance_reg['feature'].map(
    lambda x: feature_names_map.get(x, x)
)

output_path = os.path.join(OUTPUT_DIR, '04_feature_importance_regression.csv')
df_feature_importance_reg.to_csv(output_path, index=False)
print(f"✓ Guardado: {output_path}")
print(f"  Filas: {len(df_feature_importance_reg):,}")

# ============================================================================
# TABLA 5: FEATURE IMPORTANCE (CLASIFICACIÓN)
# ============================================================================

print("\n5. Creando tabla de feature importance (clasificación)...")
print("-"*80)

df_shap_class = pd.read_csv('classification_results/shap_importance_LightGBM.csv')
df_shap_class.rename(columns={
    'feature': 'Feature',
    'mean_abs_shap': 'Importance'
}, inplace=True)

df_shap_class['Feature_Name'] = df_shap_class['Feature'].map(
    lambda x: feature_names_map.get(x, x)
)

# Agregar ranking
df_shap_class['Rank'] = range(1, len(df_shap_class) + 1)

output_path = os.path.join(OUTPUT_DIR, '05_feature_importance_classification.csv')
df_shap_class.to_csv(output_path, index=False)
print(f"✓ Guardado: {output_path}")
print(f"  Filas: {len(df_shap_class):,}")

# ============================================================================
# TABLA 6: ESTADÍSTICAS AGREGADAS POR MÉTODO DE DESCUBRIMIENTO
# ============================================================================

print("\n6. Creando estadísticas por método de descubrimiento...")
print("-"*80)

df_by_method = df_main.groupby('discovery_method_simple').agg({
    'pl_name': 'count',
    'pl_rade': ['mean', 'median', 'std'],
    'pl_bmasse': ['mean', 'median', 'std'],
    'pl_orbper': ['mean', 'median'],
    'st_met': ['mean', 'median'],
    'disc_year': ['min', 'max']
}).reset_index()

df_by_method.columns = [
    'Method', 'Count',
    'Radius_Mean', 'Radius_Median', 'Radius_Std',
    'Mass_Mean', 'Mass_Median', 'Mass_Std',
    'Period_Mean', 'Period_Median',
    'Metallicity_Mean', 'Metallicity_Median',
    'First_Discovery', 'Last_Discovery'
]

output_path = os.path.join(OUTPUT_DIR, '06_stats_by_method.csv')
df_by_method.to_csv(output_path, index=False)
print(f"✓ Guardado: {output_path}")
print(f"  Filas: {len(df_by_method):,}")

# ============================================================================
# TABLA 7: EVOLUCIÓN TEMPORAL DE DESCUBRIMIENTOS
# ============================================================================

print("\n7. Creando datos de evolución temporal...")
print("-"*80)

df_temporal = df_main.groupby(['disc_year', 'discovery_method_simple']).agg({
    'pl_name': 'count'
}).reset_index()

df_temporal.rename(columns={
    'disc_year': 'Year',
    'discovery_method_simple': 'Method',
    'pl_name': 'Discoveries'
}, inplace=True)

# Agregar acumulado
df_temporal_sorted = df_temporal.sort_values(['Method', 'Year'])
df_temporal_sorted['Cumulative_Discoveries'] = df_temporal_sorted.groupby('Method')['Discoveries'].cumsum()

output_path = os.path.join(OUTPUT_DIR, '07_temporal_evolution.csv')
df_temporal_sorted.to_csv(output_path, index=False)
print(f"✓ Guardado: {output_path}")
print(f"  Filas: {len(df_temporal_sorted):,}")

# ============================================================================
# TABLA 8: DISTRIBUCIÓN POR TIPO DE PLANETA
# ============================================================================

print("\n8. Creando distribución por tipo de planeta...")
print("-"*80)

df_planet_types = df_main.groupby('planet_type').agg({
    'pl_name': 'count',
    'pl_rade': ['mean', 'std'],
    'pl_bmasse': ['mean', 'std'],
    'in_habitable_zone': 'sum'
}).reset_index()

df_planet_types.columns = [
    'Planet_Type', 'Count',
    'Radius_Mean', 'Radius_Std',
    'Mass_Mean', 'Mass_Std',
    'In_Habitable_Zone'
]

# Calcular porcentaje
df_planet_types['Percentage'] = (df_planet_types['Count'] / df_planet_types['Count'].sum() * 100)

output_path = os.path.join(OUTPUT_DIR, '08_planet_type_distribution.csv')
df_planet_types.to_csv(output_path, index=False)
print(f"✓ Guardado: {output_path}")
print(f"  Filas: {len(df_planet_types):,}")

# ============================================================================
# TABLA 9: CORRELACIONES ENTRE FEATURES
# ============================================================================

print("\n9. Creando matriz de correlaciones...")
print("-"*80)

# Seleccionar solo columnas numéricas principales
corr_columns = [
    'st_teff', 'st_rad', 'st_mass', 'st_met', 'st_logg',
    'st_luminosity', 'st_density', 'pl_rade', 'pl_bmasse'
]

df_corr_data = df_main[corr_columns].dropna()
corr_matrix = df_corr_data.corr()

# Convertir matriz a formato long para Power BI
corr_long = corr_matrix.reset_index().melt(id_vars='index')
corr_long.columns = ['Feature_1', 'Feature_2', 'Correlation']

# Mapear nombres legibles
corr_long['Feature_1_Name'] = corr_long['Feature_1'].map(
    lambda x: feature_names_map.get(x, x)
)
corr_long['Feature_2_Name'] = corr_long['Feature_2'].map(
    lambda x: feature_names_map.get(x, x)
)

output_path = os.path.join(OUTPUT_DIR, '09_correlations.csv')
corr_long.to_csv(output_path, index=False)
print(f"✓ Guardado: {output_path}")
print(f"  Filas: {len(corr_long):,}")

# ============================================================================
# TABLA 10: KPIs PRINCIPALES
# ============================================================================

print("\n10. Creando tabla de KPIs principales...")
print("-"*80)

kpis = pd.DataFrame({
    'KPI': [
        'Total Exoplanets',
        'Total Systems',
        'Discovery Methods',
        'Best Radius Model R²',
        'Best Mass Model R²',
        'Classification Accuracy',
        'Classification ROC-AUC',
        'Planets in Habitable Zone',
        'Metal-rich Stars (%)',
        'Multi-planet Systems'
    ],
    'Value': [
        len(df_main),
        df_main['hostname'].nunique(),
        df_main['discoverymethod'].nunique(),
        df_regression_metrics[df_regression_metrics['Target'] == 'Planetary Radius']['R_Squared'].max(),
        df_regression_metrics[df_regression_metrics['Target'] == 'Planetary Mass']['R_Squared'].max(),
        df_classification['Accuracy'].max(),
        df_classification['ROC_AUC'].max(),
        df_main['in_habitable_zone'].sum(),
        (df_main['metallicity_category'] == 'Metal-rich').sum() / len(df_main) * 100,
        (df_main['sy_pnum'] > 1).sum()
    ],
    'Category': [
        'Data', 'Data', 'Data',
        'Model Performance', 'Model Performance', 'Model Performance', 'Model Performance',
        'Science', 'Science', 'Science'
    ]
})

output_path = os.path.join(OUTPUT_DIR, '10_kpis.csv')
kpis.to_csv(output_path, index=False)
print(f"✓ Guardado: {output_path}")
print(f"  Filas: {len(kpis):,}")

# ============================================================================
# RESUMEN FINAL
# ============================================================================

print("\n" + "="*80)
print("RESUMEN DE ARCHIVOS GENERADOS PARA POWER BI")
print("="*80)

print(f"\n📁 Directorio: {OUTPUT_DIR}/\n")

files_info = [
    ("01_exoplanets_main.csv", "Tabla principal con todos los exoplanetas y features"),
    ("02_regression_metrics.csv", "Métricas de modelos de regresión (radio y masa)"),
    ("03_classification_metrics.csv", "Métricas de modelo de clasificación"),
    ("04_feature_importance_regression.csv", "Importancia de features (regresión)"),
    ("05_feature_importance_classification.csv", "Importancia de features (clasificación)"),
    ("06_stats_by_method.csv", "Estadísticas agrupadas por método de descubrimiento"),
    ("07_temporal_evolution.csv", "Evolución temporal de descubrimientos"),
    ("08_planet_type_distribution.csv", "Distribución por tipo de planeta"),
    ("09_correlations.csv", "Matriz de correlaciones entre features"),
    ("10_kpis.csv", "KPIs principales del análisis")
]

for filename, description in files_info:
    filepath = os.path.join(OUTPUT_DIR, filename)
    size = os.path.getsize(filepath) / 1024  # KB
    print(f"✓ {filename:<45} ({size:>6.1f} KB)")
    print(f"  └─ {description}")

print("\n" + "="*80)
print("✅ DATOS PREPARADOS PARA POWER BI")
print("="*80)

print("""
🎯 PRÓXIMOS PASOS EN POWER BI:

1. IMPORTAR DATOS:
   - Abrir Power BI Desktop
   - Get Data → Text/CSV
   - Importar todos los archivos CSV del directorio powerbi_data/

2. CREAR RELACIONES:
   - No es necesario (cada tabla es independiente para visualizaciones)
   - Si quieres relacionar: usa 'pl_name' como clave común

3. VISUALIZACIONES SUGERIDAS:

   📊 Página 1: OVERVIEW
   - Card: Total Exoplanets, Systems, Methods
   - Donut Chart: Planets by Discovery Method
   - Line Chart: Temporal Evolution (Year vs Discoveries)
   - Map: Systems by Distance (si tienes coordenadas)

   📈 Página 2: MODEL PERFORMANCE
   - Bar Chart: Model Comparison (R² por modelo)
   - Gauge: Best Accuracy, Best ROC-AUC
   - Table: Regression Metrics (todas las métricas)
   - Clustered Bar: Performance by Target (Radius vs Mass)

   🔬 Página 3: FEATURE IMPORTANCE
   - Horizontal Bar: Top 10 Features (Classification)
   - Clustered Bar: Feature Importance by Model (Regression)
   - Treemap: Features by Importance Category

   🪐 Página 4: PLANET CHARACTERISTICS
   - Scatter Plot: Mass vs Radius (color by Planet Type)
   - Histogram: Distribution of Planetary Radius
   - Pie Chart: Planet Type Distribution
   - Slicer: Discovery Method, Metallicity Category

   ⭐ Página 5: STELLAR PROPERTIES
   - Scatter: Stellar Mass vs Metallicity (size by num planets)
   - Heatmap: Correlation Matrix
   - Box Plot: Metallicity by Discovery Method
   - Histogram: Stellar Temperature Distribution

4. FILTROS INTERACTIVOS:
   - Slicer: Discovery Method
   - Slicer: Discovery Year (range)
   - Slicer: Planet Type
   - Slicer: Metallicity Category
   - Slicer: In Habitable Zone (Yes/No)

5. MEDIDAS DAX SUGERIDAS:
   - Avg Radius = AVERAGE('exoplanets_main'[pl_rade])
   - Avg Mass = AVERAGE('exoplanets_main'[pl_bmasse])
   - HZ Percentage = DIVIDE([Planets in HZ], [Total Planets]) * 100
   - Metal-rich % = DIVIDE([Metal-rich Count], [Total]) * 100

6. FORMATO:
   - Tema: Astronómico (fondo oscuro azul/negro)
   - Colores: Gradiente azul-violeta-naranja
   - Fuente: Segoe UI o similar, tamaño legible
""")

print("="*80)
