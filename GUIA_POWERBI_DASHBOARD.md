# Guía Completa: Dashboard de Exoplanetas en Power BI

## 📋 Tabla de Contenidos
1. [Importar Datos](#1-importar-datos)
2. [Configuración Inicial](#2-configuración-inicial)
3. [Página 1: Overview General](#3-página-1-overview-general)
4. [Página 2: Performance de Modelos](#4-página-2-performance-de-modelos)
5. [Página 3: Feature Importance](#5-página-3-feature-importance)
6. [Página 4: Características Planetarias](#6-página-4-características-planetarias)
7. [Página 5: Propiedades Estelares](#7-página-5-propiedades-estelares)
8. [Medidas DAX](#8-medidas-dax)
9. [Formato y Diseño](#9-formato-y-diseño)

---

## 1. Importar Datos

### Paso 1.1: Abrir Power BI Desktop
- Abre Power BI Desktop
- Clic en **Home → Get Data → Text/CSV**

### Paso 1.2: Importar Archivos
Importa **todos** los archivos CSV de la carpeta `powerbi_data/`:

```
✓ 01_exoplanets_main.csv              (Tabla principal - 3,469 filas)
✓ 02_regression_metrics.csv           (Métricas regresión - 6 filas)
✓ 03_classification_metrics.csv       (Métricas clasificación - 3 filas)
✓ 04_feature_importance_regression.csv (Feature importance regresión)
✓ 05_feature_importance_classification.csv (Feature importance clasificación)
✓ 06_stats_by_method.csv              (Stats por método)
✓ 07_temporal_evolution.csv           (Evolución temporal)
✓ 08_planet_type_distribution.csv     (Distribución tipos)
✓ 09_correlations.csv                 (Correlaciones)
✓ 10_kpis.csv                         (KPIs principales)
```

**Para cada archivo:**
1. File → Import from CSV
2. Selecciona el archivo
3. En Preview: verifica que los datos se vean correctos
4. Clic en **Load**

### Paso 1.3: Verificar Importación
- En el panel derecho, verifica que aparezcan las 10 tablas
- Cada tabla debe tener su nombre (sin extensión .csv)

---

## 2. Configuración Inicial

### Paso 2.1: Renombrar Tablas (Opcional)
En el panel **Fields** (derecha), renombra para mayor claridad:
- `01_exoplanets_main` → **Exoplanets**
- `02_regression_metrics` → **Regression Metrics**
- `03_classification_metrics` → **Classification Metrics**
- etc.

### Paso 2.2: Tema Visual
1. **View → Themes**
2. Selecciona un tema oscuro o crea uno personalizado:
   - Fondo: #0a0e27 (azul oscuro espacial)
   - Texto: #e0e0e0 (gris claro)
   - Acentos: #4fc3f7 (azul), #ba68c8 (violeta), #ff9800 (naranja)

---

## 3. Página 1: OVERVIEW GENERAL

### Objetivo
Dar una visión general del dataset y descubrimientos de exoplanetas.

### Visualizaciones

#### 3.1 Cards (KPIs Principales) - Parte Superior
**Posición:** Fila superior, 4 cards horizontales

**Card 1: Total Exoplanets**
- Visualización: **Card**
- Tabla: `10_kpis`
- Campo: `Value` (filtrar por KPI = "Total Exoplanets")
- Título: "Total Exoplanetas Descubiertos"
- Formato: Sin decimales

**Card 2: Total Systems**
- Igual que anterior, filtrar por KPI = "Total Systems"
- Título: "Sistemas Estelares"

**Card 3: Discovery Methods**
- Filtrar por KPI = "Discovery Methods"
- Título: "Métodos de Detección"

**Card 4: Planets in Habitable Zone**
- Filtrar por KPI = "Planets in Habitable Zone"
- Título: "Planetas en Zona Habitable"

#### 3.2 Donut Chart: Planetas por Método
**Posición:** Izquierda central

- Visualización: **Donut Chart**
- Tabla: `Exoplanets`
- Legend: `discovery_method_simple`
- Values: Count of `pl_name`
- Título: "Distribución por Método de Descubrimiento"
- Colores:
  - Transit: Azul (#2196f3)
  - Radial Velocity: Verde (#4caf50)
  - Other: Gris (#9e9e9e)

#### 3.3 Line Chart: Evolución Temporal
**Posición:** Derecha central

- Visualización: **Line Chart**
- Tabla: `07_temporal_evolution`
- X-axis: `Year`
- Y-axis: `Cumulative_Discoveries`
- Legend: `Method`
- Título: "Evolución Temporal de Descubrimientos"
- Opciones:
  - Mostrar markers: Sí
  - Smooth lines: Sí

#### 3.4 Clustered Bar: Top 10 Sistemas
**Posición:** Inferior

- Visualización: **Clustered Bar Chart**
- Tabla: `Exoplanets`
- Y-axis: `hostname` (Top 10 by count)
- X-axis: Count of `pl_name`
- Título: "Sistemas con Más Planetas Confirmados"
- Orden: Descendente

### Filtros/Slicers para esta página:
- **Slicer:** `disc_year` (Year, tipo range slider)
- **Slicer:** `discovery_method_simple` (tipo List)

---

## 4. Página 2: PERFORMANCE DE MODELOS

### Objetivo
Mostrar métricas de performance de los modelos de ML.

### Visualizaciones

#### 4.1 Cards de Mejor Performance
**Posición:** Fila superior

**Card 1: Best Radius R²**
- Tabla: `10_kpis`
- Campo: `Value` (filtrar KPI = "Best Radius Model R²")
- Título: "Mejor R² - Radio Planetario"
- Formato: 2 decimales, % opcional

**Card 2: Best Mass R²**
- Filtrar KPI = "Best Mass Model R²"
- Título: "Mejor R² - Masa Planetaria"

**Card 3: Best Accuracy**
- Filtrar KPI = "Classification Accuracy"
- Título: "Accuracy - Clasificación"

**Card 4: Best ROC-AUC**
- Filtrar KPI = "Classification ROC-AUC"
- Título: "ROC-AUC - Clasificación"

#### 4.2 Clustered Column: Comparación Regresión
**Posición:** Izquierda

- Visualización: **Clustered Column Chart**
- Tabla: `02_regression_metrics`
- X-axis: `Model`
- Y-axis: `R_Squared`
- Legend: `Target`
- Título: "Comparación R² por Modelo (Regresión)"
- Colores:
  - Planetary Radius: #03a9f4
  - Planetary Mass: #ff9800

#### 4.3 Clustered Bar: Métricas Clasificación
**Posición:** Derecha superior

- Visualización: **Clustered Bar Chart**
- Tabla: `03_classification_metrics`
- Y-axis: `Model`
- X-axis: `ROC_AUC`
- Título: "ROC-AUC por Modelo (Clasificación)"
- Data labels: Sí (mostrar valores)

#### 4.4 Table: Detalle de Métricas
**Posición:** Inferior

- Visualización: **Table**
- Tabla: `02_regression_metrics`
- Columnas a mostrar:
  - `Model`
  - `Target`
  - `R_Squared`
  - `RMSE`
  - `MAE`
  - `Performance`
- Título: "Detalle de Métricas - Modelos de Regresión"
- Formato condicional:
  - Performance = "Excellent" → Verde
  - Performance = "Good" → Amarillo
  - Performance = "Moderate" → Naranja

---

## 5. Página 3: FEATURE IMPORTANCE

### Objetivo
Mostrar qué características son más importantes para las predicciones.

### Visualizaciones

#### 5.1 Horizontal Bar: Top 10 Features (Clasificación)
**Posición:** Izquierda

- Visualización: **Bar Chart** (horizontal)
- Tabla: `05_feature_importance_classification`
- Y-axis: `Feature_Name` (ordenar por Importance, Top 10)
- X-axis: `Importance`
- Título: "Top 10 Features - Predicción de Existencia"
- Colores: Gradiente azul oscuro → azul claro
- Data labels: Sí

#### 5.2 Clustered Bar: Feature Importance por Modelo (Regresión)
**Posición:** Derecha superior

- Visualización: **Clustered Bar Chart**
- Tabla: `04_feature_importance_regression`
- Y-axis: `Feature_Name` (filtrar Top 10 por Importance)
- X-axis: `Importance`
- Legend: `Model`
- Small multiples: `Target` (crear panel separado para Radius vs Mass)
- Título: "Feature Importance - Modelos de Regresión"

#### 5.3 Treemap: Features por Categoría
**Posición:** Inferior izquierda

- Visualización: **Treemap**
- Tabla: `04_feature_importance_regression`
- Group: `Target`
- Values: `Importance`
- Details: `Feature_Name`
- Título: "Distribución de Importancia por Target"

#### 5.4 Gauge: Importancia de Metalicidad
**Posición:** Inferior derecha

- Visualización: **Gauge**
- Tabla: `05_feature_importance_classification`
- Value: `Importance` (filtrar Feature = "st_met")
- Título: "Importancia de Metalicidad"
- Min value: 0
- Max value: 1.5
- Target: (dejar vacío o poner 0.5 como benchmark)

---

## 6. Página 4: CARACTERÍSTICAS PLANETARIAS

### Objetivo
Explorar propiedades de los exoplanetas descubiertos.

### Visualizaciones

#### 6.1 Scatter Plot: Masa vs Radio
**Posición:** Central grande

- Visualización: **Scatter Chart**
- Tabla: `Exoplanets`
- X-axis: `pl_rade` (log scale recomendado)
- Y-axis: `pl_bmasse` (log scale recomendado)
- Legend: `planet_type`
- Size: `sy_pnum` (número de planetas en sistema)
- Título: "Relación Masa-Radio de Exoplanetas"
- Opciones:
  - Zoom slider: Sí
  - Cross-hair: Sí
  - Tooltips: Agregar `pl_name`, `hostname`, `discoverymethod`

#### 6.2 Histogram: Distribución de Radios
**Posición:** Superior izquierda

- Visualización: **Column Chart** (con bins)
- Tabla: `Exoplanets`
- X-axis: `pl_rade` (crear bins automáticos)
- Y-axis: Count
- Título: "Distribución de Radios Planetarios"
- Bins: ~20-30 bins

#### 6.3 Pie Chart: Tipos de Planetas
**Posición:** Superior derecha

- Visualización: **Pie Chart**
- Tabla: `08_planet_type_distribution`
- Legend: `Planet_Type`
- Values: `Count`
- Título: "Distribución por Tipo de Planeta"
- Data labels: Mostrar porcentaje

#### 6.4 Table: Planetas en Zona Habitable
**Posición:** Inferior

- Visualización: **Table**
- Tabla: `Exoplanets`
- Filtro: `in_habitable_zone` = 1
- Columnas:
  - `pl_name`
  - `hostname`
  - `pl_rade`
  - `pl_bmasse`
  - `pl_orbper`
  - `st_met`
  - `discoverymethod`
- Título: "Planetas en Zona Habitable"

### Slicers para esta página:
- **Slicer:** `planet_type`
- **Slicer:** `discovery_method_simple`
- **Slicer:** `in_habitable_zone` (Yes/No)

---

## 7. Página 5: PROPIEDADES ESTELARES

### Objetivo
Analizar características de las estrellas anfitrionas.

### Visualizaciones

#### 7.1 Scatter: Masa Estelar vs Metalicidad
**Posición:** Central izquierda

- Visualización: **Scatter Chart**
- Tabla: `Exoplanets`
- X-axis: `st_mass`
- Y-axis: `st_met`
- Size: `sy_pnum` (número de planetas)
- Legend: `metallicity_category`
- Título: "Masa Estelar vs Metalicidad"
- Tooltips: `hostname`, `discovery_method_simple`

#### 7.2 Heatmap: Matriz de Correlaciones
**Posición:** Central derecha

- Visualización: **Matrix** o usar custom visual "Heatmap"
- Tabla: `09_correlations`
- Rows: `Feature_1_Name`
- Columns: `Feature_2_Name`
- Values: `Correlation`
- Título: "Matriz de Correlaciones"
- Formato condicional:
  - Correlación > 0.7: Verde oscuro
  - Correlación 0.3-0.7: Verde claro
  - Correlación -0.3 a 0.3: Gris
  - Correlación < -0.3: Rojo

#### 7.3 Box Plot: Metalicidad por Método
**Posición:** Inferior izquierda

- Visualización: **Box and Whisker** (si disponible) o **Clustered Column con error bars**
- Tabla: `Exoplanets`
- Category: `discovery_method_simple`
- Values: `st_met`
- Título: "Metalicidad por Método de Descubrimiento"

#### 7.4 Histogram: Temperatura Estelar
**Posición:** Inferior derecha

- Visualización: **Column Chart**
- Tabla: `Exoplanets`
- X-axis: `st_teff` (bins automáticos)
- Y-axis: Count
- Título: "Distribución de Temperatura Estelar"

---

## 8. Medidas DAX

### Crear Medidas Calculadas

En Power BI, ve a **Modeling → New Measure** y crea las siguientes:

```dax
// Promedio de Radio Planetario
Avg Radius = AVERAGE(Exoplanets[pl_rade])

// Promedio de Masa Planetaria
Avg Mass = AVERAGE(Exoplanets[pl_bmasse])

// Porcentaje en Zona Habitable
HZ Percentage =
DIVIDE(
    CALCULATE(COUNT(Exoplanets[pl_name]), Exoplanets[in_habitable_zone] = 1),
    COUNT(Exoplanets[pl_name])
) * 100

// Porcentaje de Estrellas Metal-rich
Metal Rich % =
DIVIDE(
    CALCULATE(COUNT(Exoplanets[hostname]), Exoplanets[metallicity_category] = "Metal-rich"),
    COUNT(Exoplanets[hostname])
) * 100

// Total de Planetas
Total Planets = COUNT(Exoplanets[pl_name])

// Total de Sistemas
Total Systems = DISTINCTCOUNT(Exoplanets[hostname])

// Promedio de Planetas por Sistema
Avg Planets per System =
DIVIDE([Total Planets], [Total Systems], 0)

// Mejor R² de Regresión
Best Regression R2 =
MAX('Regression Metrics'[R_Squared])

// Mejor ROC-AUC de Clasificación
Best Classification AUC =
MAX('Classification Metrics'[ROC_AUC])

// Tasa de Descubrimiento (últimos 5 años)
Recent Discovery Rate =
CALCULATE(
    COUNT(Exoplanets[pl_name]),
    Exoplanets[disc_year] >= YEAR(TODAY()) - 5
)
```

---

## 9. Formato y Diseño

### Paleta de Colores Astronómica

**Colores Principales:**
```
Azul Oscuro Espacial: #0a0e27
Azul Nebulosa:        #1e3a8a
Azul Brillante:       #3b82f6
Violeta Cósmico:      #7c3aed
Naranja Estrella:     #f59e0b
Verde Habitabilidad:  #10b981
Rojo Advertencia:     #ef4444
```

**Aplicar Tema:**
1. View → Themes → Customize current theme
2. **Background:** #0a0e27
3. **Foreground (texto):** #e5e7eb
4. **Accent 1:** #3b82f6 (azul)
5. **Accent 2:** #7c3aed (violeta)
6. **Accent 3:** #f59e0b (naranja)

### Títulos de Páginas
- **Fuente:** Segoe UI Semibold
- **Tamaño:** 24pt
- **Color:** #e5e7eb

### Títulos de Visualizaciones
- **Fuente:** Segoe UI
- **Tamaño:** 14pt
- **Color:** #9ca3af

### Bordes y Fondos
- **Fondo de visualización:** #1e293b (gris oscuro suave)
- **Bordes:** 1px, color #334155

### Grids y Ejes
- **Color de grid:** #374151 (muy sutil)
- **Líneas de eje:** #4b5563

---

## 10. Tips Finales

### Interactividad
1. **Cross-filtering:** Habilita en todas las visualizaciones para que al hacer clic en una, se filtren las demás
2. **Drill-through:** Crea páginas de detalle para explorar planetas individuales
3. **Tooltips personalizados:** Crea páginas pequeñas como tooltips con información adicional

### Performance
1. Limita el número de visualizaciones por página (máximo 6-8)
2. Usa filtros de página en lugar de filtros de visual cuando sea posible
3. Considera agregaciones pre-calculadas para datasets grandes

### Publicación
1. **File → Publish to web** (si quieres compartir públicamente)
2. **File → Publish → Power BI Service** (para compartir en organización)
3. Programa actualizaciones automáticas de datos si es necesario

---

## 📚 Recursos Adicionales

**Documentación Oficial:**
- [Power BI Visualization Types](https://docs.microsoft.com/en-us/power-bi/visuals/power-bi-visualization-types-for-reports-and-q-and-a)
- [DAX Basics](https://docs.microsoft.com/en-us/power-bi/transform-model/desktop-quickstart-learn-dax-basics)

**Inspiración de Dashboards:**
- [Power BI Community Gallery](https://community.powerbi.com/t5/Data-Stories-Gallery/bd-p/DataStoriesGallery)

---

## ✅ Checklist Final

- [ ] Todos los 10 archivos CSV importados
- [ ] Tema astronómico aplicado
- [ ] 5 páginas creadas (Overview, Performance, Features, Planets, Stellar)
- [ ] Cards de KPIs en Overview
- [ ] Gráficos de comparación de modelos
- [ ] Feature importance visualizado
- [ ] Scatter plot masa-radio con colores
- [ ] Slicers funcionales
- [ ] Medidas DAX creadas
- [ ] Títulos descriptivos en todas las visualizaciones
- [ ] Formato de números apropiado (decimales, %)
- [ ] Cross-filtering habilitado
- [ ] Prueba de interactividad (clic en diferentes elementos)

---

**¡Dashboard listo para presentar tu análisis de exoplanetas!** 🚀🌌

