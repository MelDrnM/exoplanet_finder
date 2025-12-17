#!/usr/bin/env python3
"""
Clasificación Binaria: Predicción de Existencia de Exoplanetas
==============================================================

Objetivo: Predecir si una estrella tiene planetas basándose únicamente
en sus características estelares.

Problema: Clasificación binaria
Target: has_planets (1 = tiene planetas, 0 = no tiene planetas)
Features: Propiedades estelares (Teff, mass, radius, metalicidad, etc.)

Autor: Melinda Duran Michaels
Fecha: Diciembre 2025
"""

import pandas as pd
import numpy as np
import warnings
from datetime import datetime
import os

# Machine Learning
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, classification_report, confusion_matrix,
    roc_curve
)

import lightgbm as lgb
import shap

# Visualización
import matplotlib.pyplot as plt
import seaborn as sns

warnings.filterwarnings('ignore')

# ============================================================================
# CONFIGURACIÓN
# ============================================================================

INPUT_FILE = 'binary_classification_dataset.csv'
OUTPUT_DIR = 'classification_results'
RANDOM_SEED = 42
TIMESTAMP = datetime.now().strftime('%Y%m%d_%H%M%S')

plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")

print("\n" + "="*80)
print(" "*15 + "CLASIFICACIÓN: EXISTENCIA DE EXOPLANETAS")
print("="*80)
print(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"Random Seed: {RANDOM_SEED}")
print(f"Output Directory: {OUTPUT_DIR}")
print("="*80)

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ============================================================================
# PARTE 1: CARGA Y EXPLORACIÓN DE DATOS
# ============================================================================

print("\n" + "="*80)
print("CARGANDO DATASET")
print("="*80)

df = pd.read_csv(INPUT_FILE)

print(f"✓ Dataset cargado: {len(df):,} estrellas")
print(f"✓ Features: {len(df.columns) - 2} (target: has_planets, metadata: source)")

print("\nDistribución de clases:")
print(df['has_planets'].value_counts())
print(f"\nBalance: {df['has_planets'].value_counts().min() / df['has_planets'].value_counts().max():.2f}")

print("\nCompletitud de datos:")
completeness = (df.notna().sum() / len(df) * 100).sort_values(ascending=False)
for col, pct in completeness.items():
    if col not in ['source', 'has_planets']:
        status = "✓" if pct >= 80 else "⚠" if pct >= 50 else "✗"
        print(f"  {status} {col:15s}: {pct:5.1f}%")

# ============================================================================
# PARTE 2: FEATURE ENGINEERING
# ============================================================================

print("\n" + "="*80)
print("FEATURE ENGINEERING")
print("="*80)

df_eng = df.copy()

# 1. Luminosidad estelar
df_eng['st_luminosity'] = (df_eng['st_rad'] ** 2) * ((df_eng['st_teff'] / 5778) ** 4)
print("✓ st_luminosity: Calculada con Stefan-Boltzmann")

# 2. Densidad estelar
df_eng['st_density'] = df_eng['st_mass'] / ((df_eng['st_rad'] ** 3) + 1e-10)
print("✓ st_density: Densidad estelar aproximada")

# 3. Ratio masa/radio
df_eng['st_mass_rad_ratio'] = df_eng['st_mass'] / (df_eng['st_rad'] + 1e-10)
print("✓ st_mass_rad_ratio: Ratio masa/radio")

# 4. Interacción masa × metalicidad (CRÍTICO según literatura)
df_eng['st_mass_x_met'] = df_eng['st_mass'] * df_eng['st_met']
print("✓ st_mass_x_met: Interacción masa × metalicidad")

# 5. Features binarias categóricas
# Alta metalicidad (threshold de literatura: [Fe/H] > 0.2)
df_eng['is_metal_rich'] = (df_eng['st_met'] > 0.2).astype(int)
print("✓ is_metal_rich: Metalicidad > 0.2 dex (binaria)")

# Estrella tipo solar (0.8-1.2 M☉)
df_eng['is_solar_mass'] = ((df_eng['st_mass'] >= 0.8) & (df_eng['st_mass'] <= 1.2)).astype(int)
print("✓ is_solar_mass: Masa 0.8-1.2 M☉ (binaria)")

# Temperatura tipo F/G/K (4500-7000 K)
df_eng['is_fgk_star'] = ((df_eng['st_teff'] >= 4500) & (df_eng['st_teff'] <= 7000)).astype(int)
print("✓ is_fgk_star: Temperatura 4500-7000 K (binaria)")

# 6. Transformaciones logarítmicas
df_eng['log_st_mass'] = np.log10(df_eng['st_mass'] + 1e-10)
df_eng['log_st_teff'] = np.log10(df_eng['st_teff'] + 1e-10)
print("✓ log_st_mass, log_st_teff: Transformaciones log")

# 7. Zona habitable estimada
# HZ_inner ~ sqrt(L / 1.1), HZ_outer ~ sqrt(L / 0.53)
HZ_inner = np.sqrt(df_eng['st_luminosity'] / 1.1)
HZ_outer = np.sqrt(df_eng['st_luminosity'] / 0.53)
df_eng['HZ_width'] = HZ_outer - HZ_inner
print("✓ HZ_width: Ancho de zona habitable (AU)")

print(f"\n✓ Total features: {len(df_eng.columns) - 2} ({len(df.columns) - 2} originales + {len(df_eng.columns) - len(df.columns)} derivadas)")

# ============================================================================
# PARTE 3: PREPROCESSING
# ============================================================================

print("\n" + "="*80)
print("PREPROCESSING")
print("="*80)

# Features a usar
feature_cols = [
    # Estelares originales (más importantes según literatura)
    'st_met',            # Metalicidad (MÁS importante)
    'st_mass',           # Masa estelar
    'st_teff',           # Temperatura
    'st_rad',            # Radio estelar
    'st_logg',           # Gravedad superficial

    # Sistema
    'sy_dist',

    # Derivadas - físicas
    'st_luminosity',
    'st_density',
    'st_mass_rad_ratio',

    # Derivadas - interacciones
    'st_mass_x_met',     # Interacción CRÍTICA

    # Derivadas - log
    'log_st_mass',
    'log_st_teff',

    # Derivadas - categóricas (binarias)
    'is_metal_rich',     # CRÍTICA según literatura
    'is_solar_mass',
    'is_fgk_star',

    # Zona habitable
    'HZ_width'
]

print(f"Features seleccionadas: {len(feature_cols)}")
for i, f in enumerate(feature_cols, 1):
    print(f"  {i:2d}. {f}")

# Filtrar casos completos
df_subset = df_eng[feature_cols + ['has_planets']].copy()

print(f"\nCasos antes de filtrado: {len(df_subset):,}")
df_clean = df_subset.dropna()
print(f"Casos después de filtrado: {len(df_clean):,}")
print(f"Casos descartados: {len(df_subset) - len(df_clean):,} ({(len(df_subset) - len(df_clean))/len(df_subset)*100:.1f}%)")

# Separar features y target
X = df_clean[feature_cols]
y = df_clean['has_planets']

print(f"\n✓ X (features): {X.shape}")
print(f"✓ y (target): {y.shape}")
print(f"✓ Balance en dataset limpio: {y.value_counts()[0]} sin planetas, {y.value_counts()[1]} con planetas")

# ============================================================================
# PARTE 4: ENTRENAMIENTO DE CLASIFICADORES
# ============================================================================

print("\n" + "="*80)
print("ENTRENAMIENTO DE CLASIFICADORES")
print("="*80)

# Train-test split
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=RANDOM_SEED, stratify=y
)

print(f"\nTrain set: {X_train.shape[0]:,} muestras")
print(f"  Con planetas: {y_train.sum():,} ({y_train.sum()/len(y_train)*100:.1f}%)")
print(f"  Sin planetas: {(1-y_train).sum():,} ({(1-y_train).sum()/len(y_train)*100:.1f}%)")

print(f"\nTest set: {X_test.shape[0]:,} muestras")
print(f"  Con planetas: {y_test.sum():,} ({y_test.sum()/len(y_test)*100:.1f}%)")
print(f"  Sin planetas: {(1-y_test).sum():,} ({(1-y_test).sum()/len(y_test)*100:.1f}%)")

results = {}

# -------------------------------------------------------------------------
# Modelo 1: Logistic Regression (Baseline)
# -------------------------------------------------------------------------
print("\n" + "-"*80)
print("Modelo 1/3: Logistic Regression (Baseline)")
print("-"*80)

lr = LogisticRegression(random_state=RANDOM_SEED, max_iter=1000)
lr.fit(X_train, y_train)
y_pred_lr = lr.predict(X_test)
y_proba_lr = lr.predict_proba(X_test)[:, 1]

# Métricas
acc_lr = accuracy_score(y_test, y_pred_lr)
prec_lr = precision_score(y_test, y_pred_lr)
rec_lr = recall_score(y_test, y_pred_lr)
f1_lr = f1_score(y_test, y_pred_lr)
auc_lr = roc_auc_score(y_test, y_proba_lr)

results['Logistic'] = {
    'model': lr,
    'y_pred': y_pred_lr,
    'y_proba': y_proba_lr,
    'accuracy': acc_lr,
    'precision': prec_lr,
    'recall': rec_lr,
    'f1': f1_lr,
    'roc_auc': auc_lr
}

print(f"✓ Accuracy:  {acc_lr:.4f}")
print(f"✓ Precision: {prec_lr:.4f}")
print(f"✓ Recall:    {rec_lr:.4f}")
print(f"✓ F1 Score:  {f1_lr:.4f}")
print(f"✓ ROC-AUC:   {auc_lr:.4f}")

# -------------------------------------------------------------------------
# Modelo 2: Random Forest
# -------------------------------------------------------------------------
print("\n" + "-"*80)
print("Modelo 2/3: Random Forest")
print("-"*80)

rf = RandomForestClassifier(
    n_estimators=500,
    max_depth=15,
    min_samples_split=10,
    min_samples_leaf=4,
    random_state=RANDOM_SEED,
    n_jobs=-1
)

print("Entrenando... (30-60 segundos)")
rf.fit(X_train, y_train)
y_pred_rf = rf.predict(X_test)
y_proba_rf = rf.predict_proba(X_test)[:, 1]

acc_rf = accuracy_score(y_test, y_pred_rf)
prec_rf = precision_score(y_test, y_pred_rf)
rec_rf = recall_score(y_test, y_pred_rf)
f1_rf = f1_score(y_test, y_pred_rf)
auc_rf = roc_auc_score(y_test, y_proba_rf)

results['RandomForest'] = {
    'model': rf,
    'y_pred': y_pred_rf,
    'y_proba': y_proba_rf,
    'accuracy': acc_rf,
    'precision': prec_rf,
    'recall': rec_rf,
    'f1': f1_rf,
    'roc_auc': auc_rf
}

print(f"✓ Accuracy:  {acc_rf:.4f}")
print(f"✓ Precision: {prec_rf:.4f}")
print(f"✓ Recall:    {rec_rf:.4f}")
print(f"✓ F1 Score:  {f1_rf:.4f}")
print(f"✓ ROC-AUC:   {auc_rf:.4f}")

# -------------------------------------------------------------------------
# Modelo 3: LightGBM
# -------------------------------------------------------------------------
print("\n" + "-"*80)
print("Modelo 3/3: LightGBM")
print("-"*80)

lgbm = lgb.LGBMClassifier(
    n_estimators=500,
    learning_rate=0.05,
    max_depth=10,
    num_leaves=31,
    random_state=RANDOM_SEED,
    n_jobs=-1,
    verbose=-1
)

print("Entrenando... (20-40 segundos)")
lgbm.fit(X_train, y_train)
y_pred_lgbm = lgbm.predict(X_test)
y_proba_lgbm = lgbm.predict_proba(X_test)[:, 1]

acc_lgbm = accuracy_score(y_test, y_pred_lgbm)
prec_lgbm = precision_score(y_test, y_pred_lgbm)
rec_lgbm = recall_score(y_test, y_pred_lgbm)
f1_lgbm = f1_score(y_test, y_pred_lgbm)
auc_lgbm = roc_auc_score(y_test, y_proba_lgbm)

results['LightGBM'] = {
    'model': lgbm,
    'y_pred': y_pred_lgbm,
    'y_proba': y_proba_lgbm,
    'accuracy': acc_lgbm,
    'precision': prec_lgbm,
    'recall': rec_lgbm,
    'f1': f1_lgbm,
    'roc_auc': auc_lgbm
}

print(f"✓ Accuracy:  {acc_lgbm:.4f}")
print(f"✓ Precision: {prec_lgbm:.4f}")
print(f"✓ Recall:    {rec_lgbm:.4f}")
print(f"✓ F1 Score:  {f1_lgbm:.4f}")
print(f"✓ ROC-AUC:   {auc_lgbm:.4f}")

# -------------------------------------------------------------------------
# Resumen comparativo
# -------------------------------------------------------------------------
print("\n" + "="*80)
print("RESUMEN COMPARATIVO")
print("="*80)
print(f"{'Modelo':<15} {'Accuracy':<10} {'Precision':<10} {'Recall':<10} {'F1':<10} {'ROC-AUC':<10}")
print("-"*80)
for name, res in results.items():
    print(f"{name:<15} {res['accuracy']:<10.4f} {res['precision']:<10.4f} {res['recall']:<10.4f} {res['f1']:<10.4f} {res['roc_auc']:<10.4f}")

best_model = max(results.items(), key=lambda x: x[1]['roc_auc'])[0]
print(f"\n✓ Mejor modelo: {best_model} (ROC-AUC = {results[best_model]['roc_auc']:.4f})")

# ============================================================================
# PARTE 5: ANÁLISIS SHAP
# ============================================================================

print("\n" + "="*80)
print("ANÁLISIS SHAP - INTERPRETABILIDAD")
print("="*80)

# Diccionario de nombres descriptivos para las features
feature_names_map = {
    'st_met': 'Metalicidad [Fe/H]',
    'st_mass': 'Masa Estelar [M☉]',
    'st_teff': 'Temperatura Efectiva [K]',
    'st_rad': 'Radio Estelar [R☉]',
    'st_logg': 'Gravedad Superficial [log g]',
    'sy_dist': 'Distancia [pc]',
    'st_luminosity': 'Luminosidad Estelar [L☉]',
    'st_density': 'Densidad Estelar',
    'st_mass_rad_ratio': 'Ratio Masa/Radio',
    'st_mass_x_met': 'Masa × Metalicidad',
    'log_st_mass': 'Log(Masa Estelar)',
    'log_st_teff': 'Log(Temperatura)',
    'is_metal_rich': 'Alta Metalicidad (>0.2)',
    'is_solar_mass': 'Masa Tipo Solar',
    'is_fgk_star': 'Estrella Tipo F/G/K',
    'HZ_width': 'Ancho Zona Habitable [AU]'
}

for model_name in ['RandomForest', 'LightGBM']:
    print(f"\nModelo: {model_name}")
    print("-"*80)

    try:
        # Crear copia de X_test con nombres descriptivos
        X_test_renamed = X_test.copy()
        X_test_renamed.columns = [feature_names_map.get(col, col) for col in X_test.columns]

        explainer = shap.TreeExplainer(results[model_name]['model'])
        shap_values = explainer.shap_values(X_test)

        # Para clasificación binaria, shap_values puede ser lista de 2 arrays
        if isinstance(shap_values, list):
            shap_values = shap_values[1]  # Clase positiva (has_planets=1)

        # Summary plot con nombres descriptivos
        plt.figure(figsize=(12, 8))
        shap.summary_plot(shap_values, X_test_renamed, show=False, max_display=15)
        plt.title(f'Importancia de Características (SHAP): {model_name}', fontsize=14, fontweight='bold', pad=20)
        plt.xlabel('Valor SHAP (impacto en la predicción)', fontsize=11)
        plt.tight_layout()

        output_path = os.path.join(OUTPUT_DIR, f'shap_{model_name}.png')
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"✓ Plot guardado: {output_path}")

        # Feature importance con nombres descriptivos
        feature_importance = pd.DataFrame({
            'feature': [feature_names_map.get(col, col) for col in X_test.columns],
            'feature_code': X_test.columns,
            'mean_abs_shap': np.abs(shap_values).mean(axis=0)
        }).sort_values('mean_abs_shap', ascending=False)

        print("\nTop 10 Features:")
        for idx, row in feature_importance.head(10).iterrows():
            print(f"  {row['feature']:35s}: {row['mean_abs_shap']:.4f}")

        # Guardar CSV
        csv_path = os.path.join(OUTPUT_DIR, f'shap_importance_{model_name}.csv')
        feature_importance.to_csv(csv_path, index=False)
        print(f"✓ Guardado: {csv_path}")

    except Exception as e:
        print(f"✗ Error en SHAP: {e}")

# ============================================================================
# PARTE 6: VISUALIZACIONES
# ============================================================================

print("\n" + "="*80)
print("GENERANDO VISUALIZACIONES")
print("="*80)

# -------------------------------------------------------------------------
# 1. Matriz de confusión (mejor modelo)
# -------------------------------------------------------------------------
best_y_pred = results[best_model]['y_pred']
cm = confusion_matrix(y_test, best_y_pred)

fig, axes = plt.subplots(1, 2, figsize=(15, 5))

# Confusion matrix
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', ax=axes[0])
axes[0].set_title(f'Matriz de Confusión: {best_model}', fontsize=14, fontweight='bold')
axes[0].set_ylabel('Real', fontsize=12)
axes[0].set_xlabel('Predicho', fontsize=12)
axes[0].set_xticklabels(['Sin planetas', 'Con planetas'])
axes[0].set_yticklabels(['Sin planetas', 'Con planetas'])

# ROC Curve (todos los modelos)
for name, res in results.items():
    fpr, tpr, _ = roc_curve(y_test, res['y_proba'])
    axes[1].plot(fpr, tpr, label=f"{name} (AUC={res['roc_auc']:.3f})", linewidth=2)

axes[1].plot([0, 1], [0, 1], 'k--', linewidth=1, label='Random (AUC=0.500)')
axes[1].set_xlabel('False Positive Rate', fontsize=12, fontweight='bold')
axes[1].set_ylabel('True Positive Rate', fontsize=12, fontweight='bold')
axes[1].set_title('ROC Curves - Comparación', fontsize=14, fontweight='bold')
axes[1].legend(loc='lower right')
axes[1].grid(alpha=0.3)

plt.tight_layout()
output_path = os.path.join(OUTPUT_DIR, 'classification_performance.png')
plt.savefig(output_path, dpi=300, bbox_inches='tight')
plt.close()

print(f"✓ Visualización guardada: {output_path}")

# -------------------------------------------------------------------------
# 2. Comparación de métricas
# -------------------------------------------------------------------------
metrics_df = pd.DataFrame({
    'Modelo': results.keys(),
    'Accuracy': [res['accuracy'] for res in results.values()],
    'Precision': [res['precision'] for res in results.values()],
    'Recall': [res['recall'] for res in results.values()],
    'F1': [res['f1'] for res in results.values()],
    'ROC-AUC': [res['roc_auc'] for res in results.values()]
})

fig, ax = plt.subplots(figsize=(12, 6))
metrics_df.set_index('Modelo')[['Accuracy', 'Precision', 'Recall', 'F1', 'ROC-AUC']].plot(kind='bar', ax=ax, width=0.8)
ax.set_ylabel('Score', fontsize=12, fontweight='bold')
ax.set_title('Comparación de Métricas por Modelo', fontsize=14, fontweight='bold')
ax.set_ylim([0, 1])
ax.legend(loc='lower right')
ax.grid(axis='y', alpha=0.3)
plt.xticks(rotation=0)
plt.tight_layout()

output_path = os.path.join(OUTPUT_DIR, 'metrics_comparison.png')
plt.savefig(output_path, dpi=300, bbox_inches='tight')
plt.close()

print(f"✓ Visualización guardada: {output_path}")

# ============================================================================
# PARTE 7: EXPORTAR RESULTADOS
# ============================================================================

print("\n" + "="*80)
print("EXPORTANDO RESULTADOS")
print("="*80)

# Guardar métricas CSV
csv_path = os.path.join(OUTPUT_DIR, 'metrics.csv')
metrics_df.to_csv(csv_path, index=False)
print(f"✓ Métricas guardadas: {csv_path}")

# Reporte de texto
report_path = os.path.join(OUTPUT_DIR, 'classification_report.txt')
with open(report_path, 'w') as f:
    f.write("="*80 + "\n")
    f.write("REPORTE DE CLASIFICACIÓN: EXISTENCIA DE EXOPLANETAS\n")
    f.write("="*80 + "\n\n")
    f.write(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    f.write(f"Dataset: {len(df_clean):,} estrellas\n")
    f.write(f"Features: {len(feature_cols)}\n")
    f.write(f"Modelos: {len(results)}\n\n")

    f.write("MÉTRICAS DE PERFORMANCE\n")
    f.write("-"*80 + "\n")
    f.write(metrics_df.to_string(index=False))
    f.write("\n\n")

    f.write(f"MEJOR MODELO: {best_model}\n")
    f.write("-"*80 + "\n")
    f.write(classification_report(y_test, results[best_model]['y_pred'], target_names=['Sin planetas', 'Con planetas']))

print(f"✓ Reporte guardado: {report_path}")

# ============================================================================
# RESUMEN FINAL
# ============================================================================

print("\n\n" + "="*80)
print(" "*30 + "RESUMEN FINAL")
print("="*80)

print(f"\n📊 RESULTADOS DE CLASIFICACIÓN:")
print("-"*80)
for name, res in results.items():
    print(f"{name:15s}: Accuracy={res['accuracy']:.4f}, ROC-AUC={res['roc_auc']:.4f}, F1={res['f1']:.4f}")

print(f"\n🎯 OBJETIVO: Accuracy > 0.60 (equivalente a R² > 0.60)")
best_acc = results[best_model]['accuracy']
if best_acc >= 0.60:
    print(f"✅ OBJETIVO CUMPLIDO: {best_model} logró Accuracy = {best_acc:.4f} (> 0.60)")
else:
    print(f"⚠️ OBJETIVO NO CUMPLIDO: Mejor accuracy = {best_acc:.4f} (< 0.60)")

print("\n" + "="*80)
print("✅ CLASIFICACIÓN COMPLETADA")
print("="*80)

print(f"\n📁 Resultados guardados en: {OUTPUT_DIR}/")
print("\nArchivos generados:")
print("  - classification_performance.png  : Matriz de confusión + ROC curves")
print("  - metrics_comparison.png          : Comparación de métricas")
print("  - shap_*.png                      : Feature importance SHAP")
print("  - metrics.csv                     : Métricas detalladas")
print("  - classification_report.txt       : Reporte completo")

print("\n🎓 INTERPRETACIÓN ACADÉMICA:")
print("-"*80)
print("1. Metalicidad (st_met, is_metal_rich) debería estar en top 3 features")
print("2. Interacción masa×metalicidad (st_mass_x_met) valida teoría de formación")
print("3. ROC-AUC > 0.75 indica modelo útil para screening de candidatos")
print("4. Precision vs Recall trade-off: optimizar según aplicación")
print("5. Features derivadas (luminosidad, HZ_width) mejoran performance")

print("\n⚠️ LIMITACIONES:")
print("-"*80)
print("1. Dataset 'sin planetas' es SINTÉTICO (perturbación de estrellas con planetas)")
print("2. Modelo aprende a distinguir variaciones sintéticas, no población real")
print("3. Para validación real, necesitas datos de SIMBAD/Gaia de estrellas sin planetas")
print("4. Sesgo: estrellas 'sin planetas' pueden tener planetas no detectados aún")

print("\n🚀 PRÓXIMOS PASOS:")
print("-"*80)
print("1. Obtener datos REALES de estrellas sin planetas desde Gaia DR3")
print("2. Re-entrenar con dataset real (no sintético)")
print("3. Hyperparameter tuning para mejorar ROC-AUC")
print("4. Cross-validation estratificada para robustez")
print("5. Aplicar modelo a catálogo de estrellas candidatas")

print("\n" + "="*80)
