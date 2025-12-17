#!/usr/bin/env python3
"""
Predicción de Propiedades de Exoplanetas
=========================================

Script simplificado para predecir radio y masa planetaria usando características estelares.

Autor: Melinda Duran Michaels
Proyecto: Diplomado en Análisis de Datos
Fecha: Diciembre 2025

Metodología:
- 2 targets: Radio planetario (pl_rade), Masa planetaria (pl_bmasse)
- 3 algoritmos: Linear Regression, Random Forest, LightGBM
- 17 features: 8 estelares originales + 10 derivadas
- Interpretabilidad: SHAP TreeExplainer
- Validación: Train-test split 80-20

Tiempo estimado: 8-10 horas total
"""

import pandas as pd
import numpy as np
import sqlite3
import os
import warnings
from datetime import datetime

# Machine Learning
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error

import lightgbm as lgb

# Interpretabilidad
import shap

# Visualización
import matplotlib.pyplot as plt
import seaborn as sns

warnings.filterwarnings('ignore')

# ============================================================================
# CONFIGURACIÓN GLOBAL
# ============================================================================

DB_PATH = 'exoplanetas_real.db'
RANDOM_SEED = 42
OUTPUT_DIR = 'ml_results'
TIMESTAMP = datetime.now().strftime('%Y%m%d_%H%M%S')

# Configurar estilo de gráficos
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")

# ============================================================================
# PARTE 1: CARGA DE DATOS
# ============================================================================

def load_data():
    """
    Carga datos de la base de datos con JOIN de tablas.

    Returns:
        pd.DataFrame: DataFrame con features estelares, sistema y target variables

    Notes:
        - LEFT JOIN para preservar todos los exoplanetas incluso sin datos estelares
        - Filtra solo columnas necesarias para reducir memoria
    """
    print("\n" + "="*80)
    print("CARGANDO DATOS DESDE BASE DE DATOS")
    print("="*80)

    conn = sqlite3.connect(DB_PATH)

    query = """
    SELECT
        -- Target variables (propiedades planetarias)
        e.pl_name,
        e.pl_rade,
        e.pl_bmasse,
        e.pl_orbper,

        -- Features estelares
        s.st_teff,
        s.st_rad,
        s.st_mass,
        s.st_met,
        s.st_logg,

        -- Features del sistema
        sys.sy_dist,
        sys.sy_vmag,
        sys.sy_pnum,

        -- Método de descubrimiento
        e.discoverymethod

    FROM exoplanetas e
    LEFT JOIN estrellas s ON e.estrella_id = s.estrella_id
    LEFT JOIN sistemas_estelares sys ON s.sistema_id = sys.sistema_id
    WHERE e.pl_rade IS NOT NULL OR e.pl_bmasse IS NOT NULL
    """

    df = pd.read_sql_query(query, conn)
    conn.close()

    print(f"✓ Cargados {len(df):,} exoplanetas desde la base de datos")
    print(f"✓ Columnas: {len(df.columns)}")

    # Estadísticas de completitud
    print("\nCompletitud de datos:")
    completeness = (df.notna().sum() / len(df) * 100).sort_values(ascending=False)
    for col, pct in completeness.items():
        status = "✓" if pct >= 80 else "⚠" if pct >= 50 else "✗"
        print(f"  {status} {col:20s}: {pct:5.1f}%")

    return df


# ============================================================================
# PARTE 2: FEATURE ENGINEERING
# ============================================================================

def create_features(df):
    """
    Crea features derivadas a partir de características estelares.

    Args:
        df (pd.DataFrame): DataFrame con features originales

    Returns:
        pd.DataFrame: DataFrame con features originales + derivadas

    Features creadas (10 total):
        1. st_luminosity: Luminosidad estelar (Ley Stefan-Boltzmann)
        2. st_mass_rad_ratio: Ratio masa/radio estelar
        3. st_density: Densidad estelar aproximada
        4. st_mass_x_met: Interacción masa × metalicidad
        5. st_teff_x_rad: Interacción temperatura × radio
        6. log_st_mass: Log10 de masa estelar
        7. log_st_teff: Log10 de temperatura efectiva
        8. is_multiplanet: Sistema con múltiples planetas (binario)
        9. method_transit: Método de descubrimiento = Transit
        10. method_rv: Método de descubrimiento = Radial Velocity
    """
    print("\n" + "="*80)
    print("FEATURE ENGINEERING")
    print("="*80)

    df_eng = df.copy()

    # 1. Luminosidad estelar (L/L☉) usando Ley de Stefan-Boltzmann
    # L ∝ R² × T⁴
    df_eng['st_luminosity'] = (
        (df_eng['st_rad'] ** 2) * ((df_eng['st_teff'] / 5778) ** 4)
    )
    print("✓ st_luminosity: Luminosidad estelar calculada (Stefan-Boltzmann)")

    # 2. Ratio masa/radio estelar (indicador de densidad)
    df_eng['st_mass_rad_ratio'] = df_eng['st_mass'] / (df_eng['st_rad'] + 1e-10)
    print("✓ st_mass_rad_ratio: Ratio masa/radio estelar")

    # 3. Densidad estelar aproximada (ρ ∝ M/R³)
    df_eng['st_density'] = df_eng['st_mass'] / ((df_eng['st_rad'] ** 3) + 1e-10)
    print("✓ st_density: Densidad estelar aproximada")

    # 4. Interacción masa × metalicidad
    # Justificación: Estrellas masivas con alta metalicidad favorecen planetas gigantes
    df_eng['st_mass_x_met'] = df_eng['st_mass'] * df_eng['st_met']
    print("✓ st_mass_x_met: Interacción masa × metalicidad")

    # 5. Interacción temperatura × radio
    df_eng['st_teff_x_rad'] = df_eng['st_teff'] * df_eng['st_rad']
    print("✓ st_teff_x_rad: Interacción temperatura × radio")

    # 6-7. Log transforms (para features con alta dispersión)
    df_eng['log_st_mass'] = np.log10(df_eng['st_mass'] + 1e-10)
    df_eng['log_st_teff'] = np.log10(df_eng['st_teff'] + 1e-10)
    print("✓ log_st_mass, log_st_teff: Transformaciones logarítmicas")

    # 8. Sistema multiplanetario (binario)
    df_eng['is_multiplanet'] = (df_eng['sy_pnum'] > 1).astype(int)
    print("✓ is_multiplanet: Sistema con múltiples planetas")

    # 9-10. Dummies para método de descubrimiento (solo top 2)
    df_eng['method_transit'] = (df_eng['discoverymethod'] == 'Transit').astype(int)
    df_eng['method_rv'] = (df_eng['discoverymethod'] == 'Radial Velocity').astype(int)
    print("✓ method_transit, method_rv: One-hot encoding de métodos")

    print(f"\n✓ Total features: {len(df_eng.columns)} ({len(df.columns)} originales + {len(df_eng.columns) - len(df.columns)} derivadas)")

    return df_eng


# ============================================================================
# PARTE 3: PREPROCESSING
# ============================================================================

def preprocess(df, target_col):
    """
    Preprocesa datos para entrenamiento: selección de features, filtrado de NaN.

    Args:
        df (pd.DataFrame): DataFrame con todas las features
        target_col (str): Nombre de la columna target ('pl_rade' o 'pl_bmasse')

    Returns:
        tuple: (X, y, df_clean)
            - X: Features (pd.DataFrame)
            - y: Target variable transformada (pd.Series)
            - df_clean: DataFrame completo sin NaN

    Notes:
        - NO imputa datos faltantes (estrategia de complete-case para velocidad)
        - Aplica transformación log10 al target si es radio o masa
        - Features finales: 17 variables
    """
    print("\n" + "="*80)
    print(f"PREPROCESSING PARA TARGET: {target_col}")
    print("="*80)

    # Features a usar (17 total)
    feature_cols = [
        # Estelares originales (5)
        'st_teff', 'st_rad', 'st_mass', 'st_met', 'st_logg',

        # Sistema (2)
        'sy_dist', 'sy_pnum',

        # Derivadas - propiedades físicas (3)
        'st_luminosity', 'st_mass_rad_ratio', 'st_density',

        # Derivadas - interacciones (2)
        'st_mass_x_met', 'st_teff_x_rad',

        # Derivadas - log transforms (2)
        'log_st_mass', 'log_st_teff',

        # Derivadas - categóricas (3)
        'is_multiplanet', 'method_transit', 'method_rv'
    ]

    # Filtrar casos completos (dropna strategy - más rápido que imputar)
    df_subset = df[feature_cols + [target_col]].copy()

    print(f"Casos antes de filtrado: {len(df_subset):,}")

    df_clean = df_subset.dropna()

    print(f"Casos después de filtrado: {len(df_clean):,}")
    print(f"Casos descartados: {len(df_subset) - len(df_clean):,} ({(len(df_subset) - len(df_clean))/len(df_subset)*100:.1f}%)")

    if len(df_clean) < 100:
        print("\n⚠ WARNING: Muy pocos casos completos. Considerar imputación en versión futura.")

    # Separar features y target
    X = df_clean[feature_cols]
    y = df_clean[target_col].copy()

    # Transformación log10 del target (propiedades planetarias span órdenes de magnitud)
    if target_col in ['pl_rade', 'pl_bmasse', 'pl_orbper']:
        print(f"\n✓ Aplicando transformación log10 al target")
        print(f"  Rango original: [{y.min():.3f}, {y.max():.3f}]")
        y = np.log10(y + 1e-10)
        print(f"  Rango log-space: [{y.min():.3f}, {y.max():.3f}]")

    print(f"\n✓ Features: {X.shape}")
    print(f"✓ Target: {y.shape}")

    return X, y, df_clean


# ============================================================================
# PARTE 4: ENTRENAMIENTO DE MODELOS
# ============================================================================

def train_models(X, y, target_name):
    """
    Entrena 3 modelos: Linear Regression, Random Forest, LightGBM.

    Args:
        X (pd.DataFrame): Features de entrenamiento
        y (pd.Series): Target variable (en log-space si aplica)
        target_name (str): Nombre del target para logging

    Returns:
        tuple: (results, X_train, X_test, y_test)
            - results (dict): Diccionario con resultados por modelo
            - X_train, X_test, y_test: Para uso posterior en SHAP

    Notes:
        - Sin hyperparameter tuning (usa defaults razonables)
        - Métricas calculadas en log-space
        - Random state fijado para reproducibilidad
    """
    print("\n" + "="*80)
    print(f"ENTRENAMIENTO DE MODELOS PARA: {target_name}")
    print("="*80)

    # Train-test split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_SEED
    )

    print(f"\nTrain set: {X_train.shape[0]:,} muestras")
    print(f"Test set:  {X_test.shape[0]:,} muestras")

    results = {}

    # -------------------------------------------------------------------------
    # Modelo 1: Linear Regression (Baseline)
    # -------------------------------------------------------------------------
    print("\n" + "-"*80)
    print("Modelo 1/3: Linear Regression (Baseline)")
    print("-"*80)

    lr = LinearRegression()
    lr.fit(X_train, y_train)
    y_pred_lr = lr.predict(X_test)

    r2_lr = r2_score(y_test, y_pred_lr)
    rmse_lr = np.sqrt(mean_squared_error(y_test, y_pred_lr))
    mae_lr = mean_absolute_error(y_test, y_pred_lr)

    results['Linear'] = {
        'model': lr,
        'r2': r2_lr,
        'rmse': rmse_lr,
        'mae': mae_lr,
        'y_pred': y_pred_lr
    }

    print(f"✓ R²:   {r2_lr:.4f}")
    print(f"✓ RMSE: {rmse_lr:.4f}")
    print(f"✓ MAE:  {mae_lr:.4f}")

    # -------------------------------------------------------------------------
    # Modelo 2: Random Forest
    # -------------------------------------------------------------------------
    print("\n" + "-"*80)
    print("Modelo 2/3: Random Forest")
    print("-"*80)

    rf = RandomForestRegressor(
        n_estimators=300,
        max_depth=20,
        min_samples_split=5,
        min_samples_leaf=2,
        random_state=RANDOM_SEED,
        n_jobs=-1,
        verbose=0
    )

    print("Entrenando... (esto puede tomar 30-60 segundos)")
    rf.fit(X_train, y_train)
    y_pred_rf = rf.predict(X_test)

    r2_rf = r2_score(y_test, y_pred_rf)
    rmse_rf = np.sqrt(mean_squared_error(y_test, y_pred_rf))
    mae_rf = mean_absolute_error(y_test, y_pred_rf)

    results['RandomForest'] = {
        'model': rf,
        'r2': r2_rf,
        'rmse': rmse_rf,
        'mae': mae_rf,
        'y_pred': y_pred_rf
    }

    print(f"✓ R²:   {r2_rf:.4f}")
    print(f"✓ RMSE: {rmse_rf:.4f}")
    print(f"✓ MAE:  {mae_rf:.4f}")

    # -------------------------------------------------------------------------
    # Modelo 3: LightGBM
    # -------------------------------------------------------------------------
    print("\n" + "-"*80)
    print("Modelo 3/3: LightGBM")
    print("-"*80)

    lgbm = lgb.LGBMRegressor(
        n_estimators=300,
        learning_rate=0.05,
        max_depth=15,
        num_leaves=31,
        min_child_samples=20,
        random_state=RANDOM_SEED,
        n_jobs=-1,
        verbose=-1
    )

    print("Entrenando... (esto puede tomar 20-40 segundos)")
    lgbm.fit(X_train, y_train)
    y_pred_lgbm = lgbm.predict(X_test)

    r2_lgbm = r2_score(y_test, y_pred_lgbm)
    rmse_lgbm = np.sqrt(mean_squared_error(y_test, y_pred_lgbm))
    mae_lgbm = mean_absolute_error(y_test, y_pred_lgbm)

    results['LightGBM'] = {
        'model': lgbm,
        'r2': r2_lgbm,
        'rmse': rmse_lgbm,
        'mae': mae_lgbm,
        'y_pred': y_pred_lgbm
    }

    print(f"✓ R²:   {r2_lgbm:.4f}")
    print(f"✓ RMSE: {rmse_lgbm:.4f}")
    print(f"✓ MAE:  {mae_lgbm:.4f}")

    # -------------------------------------------------------------------------
    # Resumen comparativo
    # -------------------------------------------------------------------------
    print("\n" + "="*80)
    print("RESUMEN COMPARATIVO (log-space)")
    print("="*80)
    print(f"{'Modelo':<15} {'R²':<10} {'RMSE':<10} {'MAE':<10}")
    print("-"*80)
    for name, res in results.items():
        print(f"{name:<15} {res['r2']:<10.4f} {res['rmse']:<10.4f} {res['mae']:<10.4f}")

    best_model = max(results.items(), key=lambda x: x[1]['r2'])[0]
    print(f"\n✓ Mejor modelo: {best_model} (R² = {results[best_model]['r2']:.4f})")

    return results, X_train, X_test, y_test


# ============================================================================
# PARTE 5: SHAP ANALYSIS
# ============================================================================

def analyze_shap(model, X_train, X_test, model_name, target_name):
    """
    Análisis SHAP para interpretabilidad del modelo.

    Args:
        model: Modelo entrenado
        X_train (pd.DataFrame): Features de entrenamiento (para background)
        X_test (pd.DataFrame): Features de test
        model_name (str): Nombre del modelo
        target_name (str): Nombre del target

    Returns:
        pd.DataFrame: Feature importance basado en SHAP

    Notes:
        - Usa TreeExplainer para Random Forest y LightGBM (rápido y exacto)
        - Genera summary plot (beeswarm)
        - Calcula importancia global como mean(|SHAP|)
    """
    print("\n" + "="*80)
    print(f"ANÁLISIS SHAP: {model_name} - {target_name}")
    print("="*80)

    # Solo SHAP para modelos tree-based (rápido con TreeExplainer)
    if model_name not in ['RandomForest', 'LightGBM']:
        print(f"⚠ SHAP no aplicable a {model_name} (solo para tree-based models en esta versión simplificada)")
        return None

    # Diccionario de nombres descriptivos para las features
    feature_names_map = {
        'st_teff': 'Temperatura Efectiva [K]',
        'st_rad': 'Radio Estelar [R☉]',
        'st_mass': 'Masa Estelar [M☉]',
        'st_met': 'Metalicidad [Fe/H]',
        'st_logg': 'Gravedad Superficial [log g]',
        'sy_dist': 'Distancia [pc]',
        'sy_vmag': 'Magnitud Visual',
        'sy_pnum': 'Núm. Planetas en Sistema',
        'pl_orbper': 'Período Orbital [días]',
        'st_luminosity': 'Luminosidad Estelar [L☉]',
        'st_density': 'Densidad Estelar',
        'st_mass_rad_ratio': 'Ratio Masa/Radio',
        'st_teff_x_rad': 'Temperatura × Radio',
        'st_mass_x_met': 'Masa × Metalicidad',
        'log_st_mass': 'Log(Masa Estelar)',
        'log_sy_dist': 'Log(Distancia)',
        'is_multiplanet': 'Sistema Multiplanetario',
        'method_transit': 'Método: Tránsito',
        'method_rv': 'Método: Velocidad Radial'
    }

    try:
        # TreeExplainer (exacto y rápido)
        print("Calculando SHAP values... (10-20 segundos)")
        explainer = shap.TreeExplainer(model)
        shap_values = explainer.shap_values(X_test)

        # Crear copia de X_test con nombres descriptivos
        X_test_renamed = X_test.copy()
        X_test_renamed.columns = [feature_names_map.get(col, col) for col in X_test.columns]

        # Determinar nombre del target para el título
        target_display = {
            'pl_rade': 'Radio Planetario',
            'pl_bmasse': 'Masa Planetaria'
        }.get(target_name, target_name)

        # Summary plot (beeswarm) con nombres descriptivos
        print("Generando summary plot...")
        plt.figure(figsize=(12, 8))
        shap.summary_plot(shap_values, X_test_renamed, show=False, max_display=15)
        plt.title(f'Importancia de Características (SHAP): {model_name}\nPredicción de {target_display}',
                  fontsize=14, fontweight='bold', pad=20)
        plt.xlabel('Valor SHAP (impacto en la predicción)', fontsize=11)
        plt.tight_layout()

        output_path = os.path.join(OUTPUT_DIR, f'shap_{target_name}_{model_name}.png')
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"✓ Plot guardado: {output_path}")

        # Feature importance (mean absolute SHAP value) con nombres descriptivos
        feature_importance = pd.DataFrame({
            'feature': [feature_names_map.get(col, col) for col in X_test.columns],
            'feature_code': X_test.columns,
            'mean_abs_shap': np.abs(shap_values).mean(axis=0)
        }).sort_values('mean_abs_shap', ascending=False)

        print("\nTop 10 Features (por importancia SHAP):")
        print("-"*60)
        for idx, row in feature_importance.head(10).iterrows():
            print(f"  {row['feature']:35s}: {row['mean_abs_shap']:.4f}")

        # Guardar CSV
        csv_path = os.path.join(OUTPUT_DIR, f'shap_importance_{target_name}_{model_name}.csv')
        feature_importance.to_csv(csv_path, index=False)
        print(f"\n✓ Feature importance guardado: {csv_path}")

        return feature_importance

    except Exception as e:
        print(f"✗ Error en análisis SHAP: {e}")
        return None


# ============================================================================
# PARTE 6: VISUALIZACIONES
# ============================================================================

def plot_results(results, y_test, target_name):
    """
    Genera visualizaciones de resultados de modelos.

    Args:
        results (dict): Diccionario con resultados de modelos
        y_test (pd.Series): Target real de test set
        target_name (str): Nombre del target

    Notes:
        - Genera 2 subplots: comparación de R² y predicted vs actual
        - Usa el mejor modelo para scatter plot
    """
    print("\n" + "="*80)
    print(f"GENERANDO VISUALIZACIONES: {target_name}")
    print("="*80)

    fig, axes = plt.subplots(1, 2, figsize=(15, 5))

    # -------------------------------------------------------------------------
    # Subplot 1: Comparación de R²
    # -------------------------------------------------------------------------
    r2_scores = {name: res['r2'] for name, res in results.items()}
    colors = ['#3498db', '#2ecc71', '#f39c12']

    bars = axes[0].bar(r2_scores.keys(), r2_scores.values(), color=colors, alpha=0.7, edgecolor='black')
    axes[0].set_ylabel('R² Score', fontsize=12, fontweight='bold')
    axes[0].set_title(f'Comparación de Modelos - {target_name}', fontsize=14, fontweight='bold')
    axes[0].set_ylim([0, 1])
    axes[0].grid(axis='y', alpha=0.3)

    # Agregar valores sobre las barras
    for bar in bars:
        height = bar.get_height()
        axes[0].text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.3f}',
                    ha='center', va='bottom', fontweight='bold')

    # -------------------------------------------------------------------------
    # Subplot 2: Predicted vs Actual (mejor modelo)
    # -------------------------------------------------------------------------
    best_model_name = max(results.items(), key=lambda x: x[1]['r2'])[0]
    best_result = results[best_model_name]

    # Scatter
    axes[1].scatter(y_test, best_result['y_pred'], alpha=0.5, s=30, edgecolors='black', linewidth=0.5)

    # Línea diagonal perfecta
    min_val = min(y_test.min(), best_result['y_pred'].min())
    max_val = max(y_test.max(), best_result['y_pred'].max())
    axes[1].plot([min_val, max_val], [min_val, max_val], 'r--', linewidth=2, label='Predicción perfecta')

    axes[1].set_xlabel('Actual (log10)', fontsize=12, fontweight='bold')
    axes[1].set_ylabel('Predicted (log10)', fontsize=12, fontweight='bold')
    axes[1].set_title(f'Mejor Modelo: {best_model_name}\n(R²={best_result["r2"]:.3f}, RMSE={best_result["rmse"]:.3f})',
                     fontsize=14, fontweight='bold')
    axes[1].grid(alpha=0.3)
    axes[1].legend(loc='upper left')

    # Agregar línea de tendencia
    z = np.polyfit(y_test, best_result['y_pred'], 1)
    p = np.poly1d(z)
    axes[1].plot(y_test, p(y_test), "b-", alpha=0.5, linewidth=1.5, label=f'Tendencia (pendiente={z[0]:.2f})')

    plt.tight_layout()

    output_path = os.path.join(OUTPUT_DIR, f'results_{target_name}.png')
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()

    print(f"✓ Visualización guardada: {output_path}")


# ============================================================================
# PARTE 7: EXPORTAR RESULTADOS
# ============================================================================

def export_results(results, target_name, feature_importance_dict=None):
    """
    Exporta resultados a CSV y genera reporte de texto.

    Args:
        results (dict): Resultados de modelos
        target_name (str): Nombre del target
        feature_importance_dict (dict, optional): Feature importance por modelo
    """
    print("\n" + "="*80)
    print(f"EXPORTANDO RESULTADOS: {target_name}")
    print("="*80)

    # Crear DataFrame de métricas
    metrics_df = pd.DataFrame({
        'Modelo': results.keys(),
        'R2': [res['r2'] for res in results.values()],
        'RMSE': [res['rmse'] for res in results.values()],
        'MAE': [res['mae'] for res in results.values()]
    }).sort_values('R2', ascending=False)

    csv_path = os.path.join(OUTPUT_DIR, f'metrics_{target_name}.csv')
    metrics_df.to_csv(csv_path, index=False)
    print(f"✓ Métricas guardadas: {csv_path}")

    # Reporte de texto
    report_path = os.path.join(OUTPUT_DIR, f'report_{target_name}.txt')
    with open(report_path, 'w') as f:
        f.write("="*80 + "\n")
        f.write(f"REPORTE DE PREDICCIÓN: {target_name}\n")
        f.write("="*80 + "\n\n")
        f.write(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Target: {target_name}\n")
        f.write(f"Modelos entrenados: {len(results)}\n\n")

        f.write("MÉTRICAS DE PERFORMANCE\n")
        f.write("-"*80 + "\n")
        f.write(metrics_df.to_string(index=False))
        f.write("\n\n")

        if feature_importance_dict:
            f.write("TOP FEATURES (SHAP)\n")
            f.write("-"*80 + "\n")
            for model_name, feat_imp in feature_importance_dict.items():
                if feat_imp is not None:
                    f.write(f"\n{model_name}:\n")
                    f.write(feat_imp.head(10).to_string(index=False))
                    f.write("\n")

    print(f"✓ Reporte guardado: {report_path}")


# ============================================================================
# PARTE 8: PIPELINE PRINCIPAL
# ============================================================================

def main():
    """
    Pipeline principal de ejecución.
    """
    print("\n")
    print("="*80)
    print(" "*15 + "PREDICCIÓN DE PROPIEDADES DE EXOPLANETAS")
    print("="*80)
    print(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Random Seed: {RANDOM_SEED}")
    print(f"Output Directory: {OUTPUT_DIR}")
    print("="*80)

    # Crear directorio de salida
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print(f"\n✓ Directorio de salida creado/verificado: {OUTPUT_DIR}")

    # -------------------------------------------------------------------------
    # 1. CARGAR DATOS
    # -------------------------------------------------------------------------
    df = load_data()

    # -------------------------------------------------------------------------
    # 2. FEATURE ENGINEERING
    # -------------------------------------------------------------------------
    df = create_features(df)

    # =========================================================================
    # TARGET 1: RADIO PLANETARIO (pl_rade)
    # =========================================================================
    print("\n\n")
    print("#"*80)
    print("#" + " "*78 + "#")
    print("#" + " "*20 + "TARGET 1: RADIO PLANETARIO (pl_rade)" + " "*22 + "#")
    print("#" + " "*78 + "#")
    print("#"*80)

    # 3. Preprocessing
    X_rade, y_rade, df_clean_rade = preprocess(df, 'pl_rade')

    # 4. Entrenamiento
    results_rade, X_train_rade, X_test_rade, y_test_rade = train_models(
        X_rade, y_rade, 'pl_rade'
    )

    # 5. SHAP Analysis
    feat_imp_rade = {}
    for model_name in ['RandomForest', 'LightGBM']:
        feat_imp = analyze_shap(
            results_rade[model_name]['model'],
            X_train_rade,
            X_test_rade,
            model_name,
            'pl_rade'
        )
        feat_imp_rade[model_name] = feat_imp

    # 6. Visualizaciones
    plot_results(results_rade, y_test_rade, 'pl_rade')

    # 7. Exportar resultados
    export_results(results_rade, 'pl_rade', feat_imp_rade)

    # =========================================================================
    # TARGET 2: MASA PLANETARIA (pl_bmasse)
    # =========================================================================
    print("\n\n")
    print("#"*80)
    print("#" + " "*78 + "#")
    print("#" + " "*19 + "TARGET 2: MASA PLANETARIA (pl_bmasse)" + " "*21 + "#")
    print("#" + " "*78 + "#")
    print("#"*80)

    # 3. Preprocessing
    X_mass, y_mass, df_clean_mass = preprocess(df, 'pl_bmasse')

    # 4. Entrenamiento
    results_mass, X_train_mass, X_test_mass, y_test_mass = train_models(
        X_mass, y_mass, 'pl_bmasse'
    )

    # 5. SHAP Analysis
    feat_imp_mass = {}
    for model_name in ['RandomForest', 'LightGBM']:
        feat_imp = analyze_shap(
            results_mass[model_name]['model'],
            X_train_mass,
            X_test_mass,
            model_name,
            'pl_bmasse'
        )
        feat_imp_mass[model_name] = feat_imp

    # 6. Visualizaciones
    plot_results(results_mass, y_test_mass, 'pl_bmasse')

    # 7. Exportar resultados
    export_results(results_mass, 'pl_bmasse', feat_imp_mass)

    # =========================================================================
    # RESUMEN FINAL
    # =========================================================================
    print("\n\n")
    print("="*80)
    print(" "*30 + "RESUMEN FINAL")
    print("="*80)

    print("\n📊 RADIO PLANETARIO (pl_rade):")
    print("-"*80)
    for name, res in results_rade.items():
        print(f"  {name:<15}: R² = {res['r2']:.4f}, RMSE = {res['rmse']:.4f}, MAE = {res['mae']:.4f}")

    print("\n📊 MASA PLANETARIA (pl_bmasse):")
    print("-"*80)
    for name, res in results_mass.items():
        print(f"  {name:<15}: R² = {res['r2']:.4f}, RMSE = {res['rmse']:.4f}, MAE = {res['mae']:.4f}")

    print("\n" + "="*80)
    print("✅ PIPELINE COMPLETADO EXITOSAMENTE")
    print("="*80)
    print(f"\n📁 Resultados guardados en: {OUTPUT_DIR}/")
    print("\nArchivos generados:")
    print("  - results_pl_rade.png       : Comparación de modelos (radio)")
    print("  - results_pl_bmasse.png     : Comparación de modelos (masa)")
    print("  - shap_pl_rade_*.png        : Feature importance SHAP (radio)")
    print("  - shap_pl_bmasse_*.png      : Feature importance SHAP (masa)")
    print("  - metrics_*.csv             : Métricas detalladas")
    print("  - shap_importance_*.csv     : Rankings de features")
    print("  - report_*.txt              : Reportes de texto")

    print("\n🎓 INTERPRETACIÓN ACADÉMICA:")
    print("-"*80)
    print("1. Los modelos tree-based (RF, LightGBM) típicamente superan a Linear Regression")
    print("2. SHAP values indican qué características estelares son MÁS predictivas")
    print("3. Features derivadas (luminosidad, densidad) pueden ser más importantes que originales")
    print("4. Comparar rankings SHAP entre modelos para validar consistencia")
    print("5. Log-space metrics deben interpretarse como errores relativos/multiplicativos")

    print("\n⚠️  LIMITACIONES:")
    print("-"*80)
    print("1. Modelos aprenden 'detectabilidad', no población real (sesgo observacional)")
    print("2. Dominancia de método Transit (64.7%) introduce sesgo hacia planetas grandes")
    print("3. Complete-case analysis pierde información (considerar imputación en futuro)")
    print("4. No incluye validación física (densidades, masas imposibles no filtradas)")
    print("5. Sin hyperparameter tuning (usar Optuna/GridSearch para mejorar performance)")

    print("\n🚀 PRÓXIMOS PASOS SUGERIDOS:")
    print("-"*80)
    print("1. Implementar imputación MICE para conservar más datos")
    print("2. Agregar validación física (ρ entre 0.05-20 g/cm³, 3ra Ley Kepler)")
    print("3. Hyperparameter tuning con Optuna (puede mejorar R² en +5-10%)")
    print("4. Probar stacking ensemble (combinar RF + LightGBM)")
    print("5. Agregar análisis de residuales (identificar outliers)")

    print("\n" + "="*80)


# ============================================================================
# EJECUCIÓN
# ============================================================================

if __name__ == "__main__":
    main()
