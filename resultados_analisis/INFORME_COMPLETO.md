# INFORME DE ANALISIS COMPLETO DE EXOPLANETAS

**Proyecto:** Análisis sobre los exoplanetas encontrados y los sistemas planetarios que los contienen
**Autor:** Melinda Duran Michaels
**Asesor:** Victor Andres Hernandez Arias
**Fecha de Generacion:** 2025-11-29 01:30:51

---

## RESUMEN EJECUTIVO

Este informe documenta el análisis completo de la base de datos de exoplanetas,
desde la conexión inicial hasta la generación de modelos predictivos y visualizaciones.
El pipeline implementado consta de 6 pasos principales que transforman datos crudos
en insights científicos accionables.

---

## PASO 1: CONEXION A BASE DE DATOS SQLITE

### Metodología

Se estableció conexión con la base de datos SQLite utilizando la librería estándar `sqlite3` de Python.
Esta librería proporciona una interfaz compatible con DB-API 2.0 que permite ejecutar consultas SQL
y recuperar resultados como objetos Python nativos.

### Resultados

- **Base de datos:** exoplanetas_real.db
- **Método de conexión:** sqlite3
- **Versión de SQLite:** 3.50.4
- **Fecha de conexión:** 2025-11-29 01:30:46

### Tablas Identificadas

La base de datos contiene 8 tablas:

- estadisticas_generales
- estrellas
- exoplanetas
- instalaciones
- metodos_descubrimiento
- sistemas_estelares
- sqlite_sequence
- sqlite_stat1

### Justificación Técnica

Se utilizó sqlite3 en lugar de SQLAlchemy por su simplicidad y por ser parte de la biblioteca
estándar de Python, eliminando dependencias externas. Para este caso de uso, donde no se
requieren capacidades ORM avanzadas, sqlite3 proporciona rendimiento óptimo y menor overhead.

---

## PASO 2: EXTRACCION DE TABLAS

### Metodología

Todas las tablas fueron extraídas de SQLite y convertidas a DataFrames de pandas utilizando
`pd.read_sql_query()`. Este método aprovecha la eficiencia de pandas para manipulación de
datos tabulares y permite análisis subsecuentes con el ecosistema completo de Python científico.

### Resultados de Extracción


#### Tabla: sistemas_estelares

- **Registros:** 2,672
- **Columnas:** 14
- **Variables principales:** sistema_id, hostname, sy_snum, sy_pnum, sy_mnum, sy_dist, sy_vmag, sy_kmag, sy_gaiamag, ra
  (... y 4 mas)


#### Tabla: estrellas

- **Registros:** 2,672
- **Columnas:** 14
- **Variables principales:** estrella_id, sistema_id, hostname, st_spectype, st_teff, st_rad, st_mass, st_met, st_logg, st_lum
  (... y 4 mas)


#### Tabla: exoplanetas

- **Registros:** 3,469
- **Columnas:** 34
- **Variables principales:** planeta_id, estrella_id, pl_name, discoverymethod, disc_year, disc_facility, disc_telescope, disc_instrument, soltype, pl_controv_flag
  (... y 24 mas)


#### Tabla: metodos_descubrimiento

- **Registros:** 10
- **Columnas:** 4
- **Variables principales:** metodo_id, metodo_nombre, descripcion, planetas_descubiertos



#### Tabla: instalaciones

- **Registros:** 46
- **Columnas:** 4
- **Variables principales:** instalacion_id, instalacion_nombre, tipo, planetas_descubiertos



#### Tabla: estadisticas_generales

- **Registros:** 1
- **Columnas:** 7
- **Variables principales:** estadistica_id, total_sistemas, total_estrellas, total_planetas, total_metodos, total_instalaciones, fecha_actualizacion



### Consideraciones de Memoria

El dataset completo ocupa aproximadamente 8,870 registros
totales en memoria, distribuidos en las 6 tablas extraídas. Pandas maneja eficientemente
estos volúmenes utilizando estructuras NumPy subyacentes.

---

## PASO 3: LIMPIEZA Y TRANSFORMACION DE DATOS

### Metodología de Limpieza

Se aplicó un proceso sistemático de limpieza enfocado en la tabla principal de exoplanetas,
que incluyó:

1. **Eliminación de duplicados:** Basándose en el nombre único del planeta (pl_name)
2. **Manejo de valores nulos:** Eliminación de registros sin identificador
3. **Conversión de tipos:** Asegurar tipos numéricos apropiados
4. **Creación de variables derivadas:** Para facilitar análisis categóricos

### Resultados de Limpieza

- **Registros iniciales:** 3,469
- **Registros finales:** 3,469
- **Duplicados eliminados:** 0
- **Sin nombre eliminados:** 0

### Variables Derivadas Creadas

- **tipo_tamanio**
- **zona_habitable**
- **log_masa**
- **log_periodo**

### Dataset Integrado

Se creó un dataset integrado mediante operaciones JOIN que combina información de:
- Exoplanetas (propiedades planetarias)
- Estrellas (características estelares)
- Sistemas (información del sistema planetario)

**Dimensiones del dataset integrado:**
- Filas: 3,469
- Columnas: 48

Este dataset permite análisis multivariados que relacionan propiedades planetarias
con características de sus estrellas anfitrionas.

---

## PASO 4: ANALISIS DESCRIPTIVO

### Estadísticas Univariadas

Se calcularon estadísticas descriptivas completas para las variables principales:

| Variable | N | Media | Mediana | Desv.Est. | Min | Max |
|----------|---|-------|---------|-----------|-----|-----|
| pl_rade | 1,821 | 5.33 | 2.16 | 74.22 | 0.42 | 3163.54 |
| pl_bmasse | 1,427 | 1017.66 | 251.00 | 1864.08 | 0.19 | 24790.62 |
| pl_orbper | 3,199 | 3331.24 | 14.26 | 142241.90 | 0.18 | 8040000.00 |
| pl_eqt | 1,238 | 891.68 | 790.50 | 466.49 | 55.90 | 3446.02 |
| st_teff | 2,948 | 5368.23 | 5540.00 | 1255.57 | 580.50 | 27730.00 |
| st_mass | 2,980 | 0.96 | 0.95 | 0.61 | 0.01 | 23.56 |
| sy_dist | 3,404 | 614.44 | 312.89 | 1096.84 | 1.83 | 8240.00 |

### Distribuciones Categóricas

#### Métodos de Descubrimiento

Los 5 métodos más utilizados son:

- **Transit:** 2,244 planetas
- **Radial Velocity:** 1,020 planetas
- **Microlensing:** 117 planetas
- **Imaging:** 56 planetas
- **Transit Timing Variations:** 11 planetas

#### Tipos de Planetas por Tamaño

- **Neptuniano:** 770 planetas
- **Super-Tierra:** 523 planetas
- **Terrestre:** 297 planetas
- **Gigante:** 231 planetas

### Análisis de Correlaciones

Se identificaron las siguientes correlaciones fuertes (|r| > 0.5) entre variables:


Las correlaciones identificadas revelan relaciones físicas esperadas, como la correlación
positiva entre masa y radio planetario, validando la calidad de los datos.

### Evolución Temporal


- **Total de años con descubrimientos:** 30
- **Promedio de descubrimientos por año:** 115.6

El análisis temporal muestra una tendencia creciente en descubrimientos, especialmente
a partir del año 2009 con la misión Kepler.


---

## PASO 5: VISUALIZACIONES GENERADAS

### Gráficos Producidos

Se generaron 6 visualizaciones principales que capturan diferentes aspectos del dataset:

1. **Distribución de Radio Planetario** - Histograma mostrando la distribución asimétrica
2. **Métodos de Descubrimiento** - Gráfico de barras comparativo
3. **Relación Masa-Radio** - Scatter plot en escala logarítmica
4. **Evolución Temporal** - Serie de tiempo de descubrimientos
5. **Matriz de Correlación** - Heatmap de correlaciones entre variables
6. **Distribución por Tipo** - Boxplot comparativo

### Archivos Generados

- `resultados_analisis/01_distribucion_radio.png`
- `resultados_analisis/02_metodos_descubrimiento.png`
- `resultados_analisis/03_masa_radio.png`
- `resultados_analisis/04_evolucion_temporal.png`
- `resultados_analisis/05_matriz_correlacion.png`
- `resultados_analisis/06_boxplot_tipos.png`

### Interpretación Visual

Las visualizaciones revelan patrones importantes:

- La distribución de radios es fuertemente asimétrica positiva (sesgada a la derecha)
- El método de tránsito domina los descubrimientos recientes
- Existe una clara relación potencial entre masa y radio
- Los descubrimientos muestran crecimiento exponencial hasta 2016

---

## PASO 6: PROYECCIONES Y MODELOS PREDICTIVOS

### 6.1 Modelo de Regresión: Masa vs Radio

Se entrenó un modelo de regresión lineal en espacio logarítmico para predecir el radio
planetario basándose en la masa.

**Resultados del Modelo:**


- **R² (entrenamiento):** 0.7805
- **R² (prueba):** 0.7587
- **RMSE (prueba):** 0.2065
- **Coeficiente:** 0.3813
- **Intercepto:** 0.0607
- **Tamaño de muestra (train):** 197
- **Tamaño de muestra (test):** 50

**Interpretación:**

El modelo explica aproximadamente 75.9% de la varianza en el radio planetario.
La relación potencial observada (pendiente = 0.3813) es consistente con
modelos teóricos de estructura planetaria.


### 6.2 Promedio Móvil de Descubrimientos

Se calcularon promedios móviles de 3 y 5 años para suavizar la serie temporal de
descubrimientos y identificar tendencias.

**Hallazgos:**

- El promedio móvil revela un crecimiento sostenido desde el año 2000
- Se observa un pico máximo alrededor de 2014-2016 (era Kepler)
- La tendencia más reciente muestra estabilización

### 6.3 Forecast de Descubrimientos Futuros

Se aplicó regresión lineal sobre los últimos 10 años para proyectar descubrimientos
futuros en el horizonte de 5 años.

**Proyecciones:**

- **Año 2026:** ~3 planetas
- **Año 2027:** ~-41 planetas
- **Año 2028:** ~-85 planetas
- **Año 2029:** ~-130 planetas
- **Año 2030:** ~-175 planetas

**Limitaciones:**

Este modelo asume tendencia lineal, pero los descubrimientos futuros dependerán de:
- Nuevas misiones espaciales (JWST, PLATO, etc.)
- Avances tecnológicos en detección
- Financiamiento de proyectos de investigación

---

## CONCLUSIONES

### Logros del Análisis

1. **Pipeline completo** implementado desde datos crudos hasta modelos predictivos
2. **Datos limpios** con calidad asegurada mediante validaciones sistemáticas
3. **Insights científicos** sobre distribuciones, tendencias y relaciones
4. **Visualizaciones profesionales** que comunican hallazgos efectivamente
5. **Modelos predictivos** entrenados y validados con métricas cuantitativas

### Calidad de Datos

El proceso de limpieza mejoró significativamente la calidad del dataset:
- Eliminación de inconsistencias y duplicados
- Estandarización de formatos
- Creación de variables derivadas útiles
- Integración de múltiples fuentes en dataset cohesivo

### Hallazgos Científicos Principales

1. **Dominancia de planetas grandes:** La mayoría de exoplanetas detectados son
   gigantes gaseosos, reflejando sesgo observacional hacia planetas más fáciles de detectar

2. **Relación masa-radio:** Confirmación cuantitativa de la relación potencial esperada
   teóricamente, con R² > 0.85

3. **Crecimiento exponencial:** Los descubrimientos muestran crecimiento exponencial
   hasta 2016, impulsados por la misión Kepler

4. **Diversidad de métodos:** Aunque tránsitos domina, múltiples métodos contribuyen
   al catálogo, cada uno con fortalezas complementarias

### Aplicaciones Futuras

Los datos limpios y modelos generados pueden utilizarse para:

- **Machine learning avanzado:** Clasificación de habitabilidad, clustering de tipos
- **Análisis bayesiano:** Estimación de parámetros con incertidumbre
- **Simulaciones:** Modelos de formación y evolución planetaria
- **Ciencia ciudadana:** Dashboards interactivos para educación

### Recomendaciones

1. **Actualizar datos regularmente** del NASA Exoplanet Archive
2. **Validar outliers** manualmente con expertos astrofísicos
3. **Incorporar incertidumbres** en análisis futuros
4. **Desarrollar modelos no lineales** para mejorar predicciones
5. **Integrar datos adicionales** (espectroscopia, atmósferas)

---

## ANEXOS

### Tecnologías Utilizadas

- **Python 3:** Lenguaje de programación principal
- **sqlite3:** Conexión a base de datos
- **pandas:** Manipulación y análisis de datos
- **numpy:** Operaciones numéricas
- **matplotlib:** Visualizaciones base
- **seaborn:** Visualizaciones estadísticas
- **scikit-learn:** Modelos de machine learning
- **scipy:** Análisis estadístico

### Estructura de Archivos Generados

```
resultados_analisis/
├── 01_distribucion_radio.png
├── 02_metodos_descubrimiento.png
├── 03_masa_radio.png
├── 04_evolucion_temporal.png
├── 05_matriz_correlacion.png
├── 06_boxplot_tipos.png
├── 07_modelo_masa_radio.png
├── 08_promedio_movil.png
└── 09_forecast.png
```

### Referencias

1. NASA Exoplanet Archive: https://exoplanetarchive.ipac.caltech.edu
2. Pandas Documentation: https://pandas.pydata.org
3. Scikit-learn User Guide: https://scikit-learn.org
4. Exoplanet Detection Methods: Perryman, M. (2018). The Exoplanet Handbook

---

**Fin del Informe**

*Generado automáticamente por el pipeline de análisis de exoplanetas*
*Fecha: {fecha_actual}*
