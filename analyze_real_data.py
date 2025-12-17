"""
Análisis Avanzado de Datos Reales de Exoplanetas
Consultas SQL especializadas para el catálogo completo
"""

import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from tabulate import tabulate

class ExoplanetAnalyzer:
    """Analizador de datos reales de exoplanetas"""
    
    def __init__(self, db_path='exoplanetas_real.db'):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
    
    def query(self, sql, title=""):
        """Ejecuta consulta y muestra resultados"""
        print("\n" + "="*90)
        if title:
            print(f"📊 {title}")
        print("="*90)
        
        df = pd.read_sql_query(sql, self.conn)
        
        if len(df) > 0:
            print(f"\n{tabulate(df, headers='keys', tablefmt='grid', showindex=False)}")
            print(f"\n📝 Total de registros: {len(df)}\n")
        else:
            print("\n⚠️  No se encontraron resultados\n")
        
        return df
    
    def analisis_1_sistemas_mas_planetas(self):
        """Sistemas con más planetas descubiertos"""
        sql = """
        SELECT 
            s.hostname AS 'Sistema Estelar',
            s.sy_pnum AS 'N° Planetas',
            ROUND(s.sy_dist, 2) AS 'Distancia (pc)',
            ROUND(s.sy_vmag, 2) AS 'Magnitud V',
            COUNT(e.planeta_id) AS 'Planetas en BD'
        FROM sistemas_estelares s
        LEFT JOIN estrellas es ON s.sistema_id = es.sistema_id
        LEFT JOIN exoplanetas e ON es.estrella_id = e.estrella_id
        WHERE s.sy_pnum >= 5
        GROUP BY s.hostname
        ORDER BY s.sy_pnum DESC, s.sy_dist ASC
        LIMIT 15
        """
        return self.query(sql, "Top 15 Sistemas con Más Planetas")
    
    def analisis_2_zona_habitable(self):
        """Exoplanetas en zona habitable potencial"""
        sql = """
        SELECT 
            e.pl_name AS 'Exoplaneta',
            s.hostname AS 'Sistema',
            ROUND(e.pl_rade, 2) AS 'Radio (R⊕)',
            ROUND(e.pl_bmasse, 2) AS 'Masa (M⊕)',
            ROUND(e.pl_eqt, 0) AS 'Temp. Eq. (K)',
            ROUND(e.pl_orbper, 2) AS 'Período (días)',
            ROUND(sy.sy_dist, 2) AS 'Distancia (pc)',
            e.discoverymethod AS 'Método',
            e.disc_year AS 'Año'
        FROM exoplanetas e
        JOIN estrellas s ON e.estrella_id = s.estrella_id
        JOIN sistemas_estelares sy ON s.sistema_id = sy.sistema_id
        WHERE e.pl_eqt BETWEEN 200 AND 350
          AND e.pl_rade BETWEEN 0.5 AND 2.5
          AND e.pl_rade IS NOT NULL
          AND e.pl_eqt IS NOT NULL
        ORDER BY sy.sy_dist ASC
        LIMIT 20
        """
        return self.query(sql, "Top 20 Candidatos en Zona Habitable (más cercanos)")
    
    def analisis_3_tipos_estelares(self):
        """Distribución de planetas por tipo estelar"""
        sql = """
        SELECT 
            SUBSTR(s.st_spectype, 1, 1) AS 'Tipo Estelar',
            COUNT(DISTINCT s.estrella_id) AS 'N° Estrellas',
            COUNT(e.planeta_id) AS 'N° Planetas',
            ROUND(AVG(s.st_teff), 0) AS 'Temp. Media (K)',
            ROUND(AVG(s.st_mass), 2) AS 'Masa Media (M☉)',
            ROUND(AVG(e.pl_rade), 2) AS 'Radio Pl. Medio (R⊕)',
            ROUND(COUNT(e.planeta_id) * 1.0 / COUNT(DISTINCT s.estrella_id), 2) AS 'Pl/Estrella'
        FROM estrellas s
        LEFT JOIN exoplanetas e ON s.estrella_id = e.estrella_id
        WHERE s.st_spectype IS NOT NULL
          AND LENGTH(s.st_spectype) > 0
        GROUP BY SUBSTR(s.st_spectype, 1, 1)
        HAVING COUNT(e.planeta_id) > 10
        ORDER BY 'Tipo Estelar'
        """
        return self.query(sql, "Planetas por Tipo Espectral de Estrella")
    
    def analisis_4_metodos_temporales(self):
        """Evolución de métodos de descubrimiento por década"""
        sql = """
        SELECT 
            CAST(disc_year/5 AS INTEGER)*5 AS 'Lustro',
            discoverymethod AS 'Método',
            COUNT(*) AS 'Planetas',
            ROUND(AVG(pl_rade), 2) AS 'Radio Medio (R⊕)',
            ROUND(AVG(pl_orbper), 1) AS 'Período Medio (días)'
        FROM exoplanetas
        WHERE disc_year IS NOT NULL
          AND disc_year >= 2000
        GROUP BY CAST(disc_year/5 AS INTEGER)*5, discoverymethod
        HAVING COUNT(*) >= 5
        ORDER BY Lustro DESC, Planetas DESC
        LIMIT 30
        """
        return self.query(sql, "Evolución de Métodos de Descubrimiento (desde 2000)")
    
    def analisis_5_extremos_orbitales(self):
        """Planetas con órbitas extremas"""
        sql = """
        SELECT 
            pl_name AS 'Planeta',
            ROUND(pl_orbper, 3) AS 'Período (días)',
            ROUND(pl_orbsmax, 4) AS 'Semi-eje (AU)',
            ROUND(pl_eqt, 0) AS 'Temp. (K)',
            discoverymethod AS 'Método',
            disc_year AS 'Año'
        FROM exoplanetas
        WHERE pl_orbper IS NOT NULL
          AND pl_orbper < 1.0
        ORDER BY pl_orbper ASC
        LIMIT 10
        
        UNION ALL
        
        SELECT 
            pl_name AS 'Planeta',
            ROUND(pl_orbper, 1) AS 'Período (días)',
            ROUND(pl_orbsmax, 2) AS 'Semi-eje (AU)',
            ROUND(pl_eqt, 0) AS 'Temp. (K)',
            discoverymethod AS 'Método',
            disc_year AS 'Año'
        FROM exoplanetas
        WHERE pl_orbper IS NOT NULL
          AND pl_orbper > 10000
        ORDER BY pl_orbper DESC
        LIMIT 10
        """
        return self.query(sql, "Órbitas Extremas (Top 10 más cortas + Top 10 más largas)")
    
    def analisis_6_densidades(self):
        """Clasificación por densidad planetaria"""
        sql = """
        SELECT 
            CASE 
                WHEN pl_dens < 0.5 THEN 'Ultra-ligero (<0.5 g/cm³)'
                WHEN pl_dens >= 0.5 AND pl_dens < 2.0 THEN 'Gaseoso (0.5-2 g/cm³)'
                WHEN pl_dens >= 2.0 AND pl_dens < 4.0 THEN 'Neptuniano (2-4 g/cm³)'
                WHEN pl_dens >= 4.0 AND pl_dens < 6.0 THEN 'Rocoso (4-6 g/cm³)'
                WHEN pl_dens >= 6.0 THEN 'Denso (>6 g/cm³)'
            END AS 'Tipo por Densidad',
            COUNT(*) AS 'Cantidad',
            ROUND(AVG(pl_dens), 2) AS 'Densidad Media (g/cm³)',
            ROUND(AVG(pl_rade), 2) AS 'Radio Medio (R⊕)',
            ROUND(AVG(pl_bmasse), 1) AS 'Masa Media (M⊕)',
            ROUND(MIN(pl_dens), 2) AS 'Densidad Min',
            ROUND(MAX(pl_dens), 2) AS 'Densidad Max'
        FROM exoplanetas
        WHERE pl_dens IS NOT NULL
          AND pl_dens > 0
        GROUP BY 
            CASE 
                WHEN pl_dens < 0.5 THEN 'Ultra-ligero (<0.5 g/cm³)'
                WHEN pl_dens >= 0.5 AND pl_dens < 2.0 THEN 'Gaseoso (0.5-2 g/cm³)'
                WHEN pl_dens >= 2.0 AND pl_dens < 4.0 THEN 'Neptuniano (2-4 g/cm³)'
                WHEN pl_dens >= 4.0 AND pl_dens < 6.0 THEN 'Rocoso (4-6 g/cm³)'
                WHEN pl_dens >= 6.0 THEN 'Denso (>6 g/cm³)'
            END
        ORDER BY AVG(pl_dens)
        """
        return self.query(sql, "Clasificación por Densidad Planetaria")
    
    def analisis_7_instalaciones_top(self):
        """Instalaciones más productivas"""
        sql = """
        SELECT 
            disc_facility AS 'Instalación',
            COUNT(DISTINCT disc_year) AS 'Años Activos',
            MIN(disc_year) AS 'Primer Desc.',
            MAX(disc_year) AS 'Último Desc.',
            COUNT(*) AS 'Total Planetas',
            COUNT(DISTINCT hostname) AS 'Sistemas',
            ROUND(AVG(pl_rade), 2) AS 'Radio Medio (R⊕)'
        FROM exoplanetas
        JOIN estrellas ON exoplanetas.estrella_id = estrellas.estrella_id
        WHERE disc_facility IS NOT NULL
        GROUP BY disc_facility
        HAVING COUNT(*) >= 10
        ORDER BY COUNT(*) DESC
        LIMIT 15
        """
        return self.query(sql, "Top 15 Instalaciones Más Productivas")
    
    def analisis_8_masa_radio(self):
        """Relación masa-radio por categoría"""
        sql = """
        SELECT 
            CASE 
                WHEN pl_radj < 0.5 THEN 'Sub-Neptuno (<0.5 RJ)'
                WHEN pl_radj >= 0.5 AND pl_radj < 1.0 THEN 'Neptuno (~1 RJ)'
                WHEN pl_radj >= 1.0 AND pl_radj < 1.5 THEN 'Júpiter (~1 RJ)'
                WHEN pl_radj >= 1.5 THEN 'Super-Júpiter (>1.5 RJ)'
            END AS 'Categoría',
            COUNT(*) AS 'Cantidad',
            ROUND(AVG(pl_radj), 3) AS 'Radio Medio (RJ)',
            ROUND(AVG(pl_bmassj), 3) AS 'Masa Media (MJ)',
            ROUND(AVG(pl_dens), 2) AS 'Densidad Media (g/cm³)',
            ROUND(AVG(pl_orbper), 1) AS 'Período Medio (días)'
        FROM exoplanetas
        WHERE pl_radj IS NOT NULL
          AND pl_bmassj IS NOT NULL
          AND pl_radj > 0
        GROUP BY 
            CASE 
                WHEN pl_radj < 0.5 THEN 'Sub-Neptuno (<0.5 RJ)'
                WHEN pl_radj >= 0.5 AND pl_radj < 1.0 THEN 'Neptuno (~1 RJ)'
                WHEN pl_radj >= 1.0 AND pl_radj < 1.5 THEN 'Júpiter (~1 RJ)'
                WHEN pl_radj >= 1.5 THEN 'Super-Júpiter (>1.5 RJ)'
            END
        ORDER BY AVG(pl_radj)
        """
        return self.query(sql, "Relación Masa-Radio por Categoría de Tamaño")
    
    def analisis_9_cercanos_tierras(self):
        """Exoplanetas cercanos similares a la Tierra"""
        sql = """
        SELECT 
            e.pl_name AS 'Planeta',
            sy.hostname AS 'Estrella',
            ROUND(sy.sy_dist, 2) AS 'Distancia (pc)',
            ROUND(e.pl_rade, 2) AS 'Radio (R⊕)',
            ROUND(e.pl_bmasse, 2) AS 'Masa (M⊕)',
            ROUND(e.pl_dens, 2) AS 'Densidad (g/cm³)',
            ROUND(e.pl_eqt, 0) AS 'Temp. (K)',
            ROUND(e.pl_orbper, 2) AS 'Período (días)',
            s.st_spectype AS 'Tipo Estelar',
            e.disc_year AS 'Año'
        FROM exoplanetas e
        JOIN estrellas s ON e.estrella_id = s.estrella_id
        JOIN sistemas_estelares sy ON s.sistema_id = sy.sistema_id
        WHERE e.pl_rade BETWEEN 0.8 AND 1.5
          AND sy.sy_dist < 100
          AND e.pl_rade IS NOT NULL
        ORDER BY sy.sy_dist ASC
        LIMIT 20
        """
        return self.query(sql, "Top 20 Planetas Cercanos Similares a la Tierra (< 100 pc)")
    
    def analisis_10_estadisticas_generales(self):
        """Estadísticas generales comprehensivas"""
        sql = """
        SELECT 
            'Total de Exoplanetas' AS 'Métrica',
            COUNT(*) AS 'Valor',
            '-' AS 'Unidad'
        FROM exoplanetas
        
        UNION ALL
        
        SELECT 
            'Sistemas Estelares',
            COUNT(DISTINCT hostname),
            'sistemas'
        FROM estrellas
        
        UNION ALL
        
        SELECT 
            'Radio Promedio',
            ROUND(AVG(pl_rade), 2),
            'R⊕'
        FROM exoplanetas
        WHERE pl_rade IS NOT NULL
        
        UNION ALL
        
        SELECT 
            'Masa Promedio',
            ROUND(AVG(pl_bmasse), 2),
            'M⊕'
        FROM exoplanetas
        WHERE pl_bmasse IS NOT NULL
        
        UNION ALL
        
        SELECT 
            'Período Orbital Promedio',
            ROUND(AVG(pl_orbper), 2),
            'días'
        FROM exoplanetas
        WHERE pl_orbper IS NOT NULL
        
        UNION ALL
        
        SELECT 
            'Distancia Media Sistemas',
            ROUND(AVG(sy_dist), 2),
            'parsecs'
        FROM sistemas_estelares
        WHERE sy_dist IS NOT NULL
        
        UNION ALL
        
        SELECT 
            'Candidatos Zona Habitable',
            COUNT(*),
            'planetas'
        FROM exoplanetas
        WHERE pl_eqt BETWEEN 200 AND 350
          AND pl_rade BETWEEN 0.5 AND 2.0
        
        UNION ALL
        
        SELECT 
            'Planetas <100 pc',
            COUNT(*),
            'planetas'
        FROM exoplanetas e
        JOIN estrellas s ON e.estrella_id = s.estrella_id
        JOIN sistemas_estelares sy ON s.sistema_id = sy.sistema_id
        WHERE sy.sy_dist < 100
        """
        return self.query(sql, "Estadísticas Generales del Catálogo")
    
    def ejecutar_todos_analisis(self):
        """Ejecuta todos los análisis"""
        print("\n" + "🌟"*45)
        print("ANÁLISIS COMPLETO DE EXOPLANETAS - DATOS REALES NASA")
        print("🌟"*45)
        
        analisis = [
            self.analisis_10_estadisticas_generales,
            self.analisis_1_sistemas_mas_planetas,
            self.analisis_2_zona_habitable,
            self.analisis_9_cercanos_tierras,
            self.analisis_3_tipos_estelares,
            self.analisis_6_densidades,
            self.analisis_8_masa_radio,
            self.analisis_5_extremos_orbitales,
            self.analisis_4_metodos_temporales,
            self.analisis_7_instalaciones_top
        ]
        
        for analisis_func in analisis:
            try:
                analisis_func()
            except Exception as e:
                print(f"\n❌ Error en análisis: {e}\n")
        
        print("\n" + "="*90)
        print("✅ ANÁLISIS COMPLETADO")
        print("="*90 + "\n")
    
    def close(self):
        """Cierra conexión"""
        self.conn.close()


def main():
    """Función principal"""
    analyzer = ExoplanetAnalyzer('/home/claude/exoplanetas_real.db')
    
    try:
        analyzer.ejecutar_todos_analisis()
    finally:
        analyzer.close()
    
    print("🔒 Análisis finalizado\n")


if __name__ == "__main__":
    main()
