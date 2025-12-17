"""
Visualización del Esquema de Base de Datos de Exoplanetas
Genera un diagrama del modelo relacional
"""

import sqlite3
import pandas as pd

def analyze_database_schema(db_path='exoplanetas.db'):
    """Analiza y muestra el esquema de la base de datos"""
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("\n" + "="*80)
    print("🗄️  ESQUEMA DE BASE DE DATOS DE EXOPLANETAS")
    print("="*80 + "\n")
    
    # Obtener todas las tablas
    cursor.execute("""
        SELECT name FROM sqlite_master 
        WHERE type='table' 
        ORDER BY name;
    """)
    tables = [row[0] for row in cursor.fetchall()]
    
    print(f"📋 Total de tablas: {len(tables)}\n")
    
    for table in tables:
        print("-" * 80)
        print(f"📊 TABLA: {table.upper()}")
        print("-" * 80)
        
        # Obtener información de columnas
        cursor.execute(f"PRAGMA table_info({table})")
        columns = cursor.fetchall()
        
        print(f"\n{'Columna':<25} {'Tipo':<15} {'Nulo':<8} {'Clave'}")
        print("="*80)
        
        for col in columns:
            col_id, name, col_type, notnull, default, pk = col
            null_str = "NO" if notnull else "SI"
            pk_str = "PK" if pk else "FK" if "id" in name.lower() and pk == 0 else ""
            print(f"{name:<25} {col_type:<15} {null_str:<8} {pk_str}")
        
        # Contar registros
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        print(f"\n✅ Registros actuales: {count}\n")
        
        # Mostrar ejemplo de datos (primeras 3 filas)
        if count > 0:
            print("📄 Ejemplo de datos (primeras 3 filas):")
            df = pd.read_sql_query(f"SELECT * FROM {table} LIMIT 3", conn)
            print(df.to_string(index=False))
            print()
    
    # Mostrar relaciones
    print("\n" + "="*80)
    print("🔗 RELACIONES ENTRE TABLAS")
    print("="*80 + "\n")
    
    relationships = [
        ("sistemas_estelares", "sistema_id", "estrellas", "sistema_id", "1:N"),
        ("estrellas", "estrella_id", "exoplanetas", "estrella_id", "1:N"),
        ("exoplanetas", "discoverymethod", "metodos_descubrimiento", "metodo_nombre", "N:1"),
        ("exoplanetas", "disc_facility", "instalaciones", "instalacion_nombre", "N:1")
    ]
    
    for parent, parent_key, child, child_key, rel_type in relationships:
        print(f"  {parent}.{parent_key} ──({rel_type})──→ {child}.{child_key}")
    
    print("\n" + "="*80)
    print("✅ Análisis completado")
    print("="*80 + "\n")
    
    conn.close()


def generate_database_stats(db_path='exoplanetas.db'):
    """Genera estadísticas detalladas de la base de datos"""
    
    conn = sqlite3.connect(db_path)
    
    print("\n" + "="*80)
    print("📊 ESTADÍSTICAS DETALLADAS")
    print("="*80 + "\n")
    
    # Estadística 1: Distribución de planetas por sistema
    print("1️⃣  DISTRIBUCIÓN DE PLANETAS POR SISTEMA")
    print("-" * 80)
    query1 = """
    SELECT 
        sy_pnum as 'Planetas por Sistema',
        COUNT(*) as 'Número de Sistemas'
    FROM sistemas_estelares
    GROUP BY sy_pnum
    ORDER BY sy_pnum
    """
    df1 = pd.read_sql_query(query1, conn)
    print(df1.to_string(index=False))
    print()
    
    # Estadística 2: Rango de temperaturas estelares
    print("\n2️⃣  CLASIFICACIÓN ESTELAR POR TEMPERATURA")
    print("-" * 80)
    query2 = """
    SELECT 
        CASE 
            WHEN st_teff >= 30000 THEN 'O (>30000 K)'
            WHEN st_teff >= 10000 THEN 'B (10000-30000 K)'
            WHEN st_teff >= 7500 THEN 'A (7500-10000 K)'
            WHEN st_teff >= 6000 THEN 'F (6000-7500 K)'
            WHEN st_teff >= 5200 THEN 'G (5200-6000 K)'
            WHEN st_teff >= 3700 THEN 'K (3700-5200 K)'
            WHEN st_teff < 3700 THEN 'M (<3700 K)'
            ELSE 'Desconocido'
        END as 'Clase Espectral',
        COUNT(*) as 'Cantidad',
        ROUND(AVG(st_teff), 0) as 'Temp. Media (K)',
        ROUND(MIN(st_teff), 0) as 'Temp. Min (K)',
        ROUND(MAX(st_teff), 0) as 'Temp. Max (K)'
    FROM estrellas
    WHERE st_teff IS NOT NULL
    GROUP BY 
        CASE 
            WHEN st_teff >= 30000 THEN 'O (>30000 K)'
            WHEN st_teff >= 10000 THEN 'B (10000-30000 K)'
            WHEN st_teff >= 7500 THEN 'A (7500-10000 K)'
            WHEN st_teff >= 6000 THEN 'F (6000-7500 K)'
            WHEN st_teff >= 5200 THEN 'G (5200-6000 K)'
            WHEN st_teff >= 3700 THEN 'K (3700-5200 K)'
            WHEN st_teff < 3700 THEN 'M (<3700 K)'
            ELSE 'Desconocido'
        END
    ORDER BY AVG(st_teff) DESC
    """
    df2 = pd.read_sql_query(query2, conn)
    print(df2.to_string(index=False))
    print()
    
    # Estadística 3: Distribución de tamaños planetarios
    print("\n3️⃣  CLASIFICACIÓN DE PLANETAS POR TAMAÑO")
    print("-" * 80)
    query3 = """
    SELECT 
        CASE 
            WHEN pl_rade < 1.25 THEN 'Terrestres (<1.25 R⊕)'
            WHEN pl_rade >= 1.25 AND pl_rade < 2.0 THEN 'Super-Tierras (1.25-2 R⊕)'
            WHEN pl_rade >= 2.0 AND pl_rade < 6.0 THEN 'Neptunos (2-6 R⊕)'
            WHEN pl_rade >= 6.0 THEN 'Gigantes (>6 R⊕)'
            ELSE 'Desconocido'
        END as 'Tipo de Planeta',
        COUNT(*) as 'Cantidad',
        ROUND(AVG(pl_rade), 2) as 'Radio Medio (R⊕)',
        ROUND(AVG(pl_bmasse), 2) as 'Masa Media (M⊕)',
        ROUND(AVG(pl_dens), 2) as 'Densidad Media (g/cm³)'
    FROM exoplanetas
    WHERE pl_rade IS NOT NULL
    GROUP BY 
        CASE 
            WHEN pl_rade < 1.25 THEN 'Terrestres (<1.25 R⊕)'
            WHEN pl_rade >= 1.25 AND pl_rade < 2.0 THEN 'Super-Tierras (1.25-2 R⊕)'
            WHEN pl_rade >= 2.0 AND pl_rade < 6.0 THEN 'Neptunos (2-6 R⊕)'
            WHEN pl_rade >= 6.0 THEN 'Gigantes (>6 R⊕)'
            ELSE 'Desconocido'
        END
    ORDER BY AVG(pl_rade)
    """
    df3 = pd.read_sql_query(query3, conn)
    print(df3.to_string(index=False))
    print()
    
    # Estadística 4: Zona habitable
    print("\n4️⃣  ANÁLISIS DE ZONA HABITABLE")
    print("-" * 80)
    query4 = """
    SELECT 
        COUNT(*) as 'Total Planetas',
        SUM(CASE WHEN pl_eqt BETWEEN 200 AND 350 THEN 1 ELSE 0 END) as 'En Zona Habitable (200-350K)',
        SUM(CASE WHEN pl_eqt BETWEEN 200 AND 350 AND pl_rade BETWEEN 0.5 AND 2.0 THEN 1 ELSE 0 END) as 'Tamaño Similar a Tierra',
        ROUND(100.0 * SUM(CASE WHEN pl_eqt BETWEEN 200 AND 350 THEN 1 ELSE 0 END) / COUNT(*), 2) as '% en Zona Habitable'
    FROM exoplanetas
    WHERE pl_eqt IS NOT NULL
    """
    df4 = pd.read_sql_query(query4, conn)
    print(df4.to_string(index=False))
    print()
    
    # Estadística 5: Tendencias temporales
    print("\n5️⃣  EVOLUCIÓN TEMPORAL DE DESCUBRIMIENTOS")
    print("-" * 80)
    query5 = """
    SELECT 
        CAST(disc_year/5 AS INTEGER)*5 as 'Lustro',
        COUNT(*) as 'Planetas Descubiertos',
        COUNT(DISTINCT disc_facility) as 'Instalaciones Activas',
        GROUP_CONCAT(DISTINCT discoverymethod) as 'Métodos Usados'
    FROM exoplanetas
    WHERE disc_year IS NOT NULL
    GROUP BY CAST(disc_year/5 AS INTEGER)*5
    ORDER BY Lustro DESC
    """
    df5 = pd.read_sql_query(query5, conn)
    print(df5.to_string(index=False))
    print()
    
    print("="*80)
    print("✅ Estadísticas completadas")
    print("="*80 + "\n")
    
    conn.close()


def main():
    """Función principal"""
    print("\n🚀 Analizador de Esquema de Base de Datos de Exoplanetas\n")
    
    # Analizar esquema
    analyze_database_schema()
    
    # Generar estadísticas
    generate_database_stats()
    
    print("✨ Análisis completo finalizado\n")


if __name__ == "__main__":
    main()
