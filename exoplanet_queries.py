"""
Consultas SQL para Análisis de Exoplanetas
Demostración de las capacidades de la base de datos relacional
"""

import sqlite3
import pandas as pd
from tabulate import tabulate

class ExoplanetQueryEngine:
    """Motor de consultas para la base de datos de exoplanetas"""
    
    def __init__(self, db_path='exoplanetas.db'):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        
    def execute_query(self, query, title=""):
        """Ejecuta una consulta y muestra los resultados formateados"""
        print("\n" + "=" * 80)
        if title:
            print(f"📊 {title}")
        print("=" * 80)
        print(f"\n💻 SQL Query:\n{query}\n")
        
        df = pd.read_sql_query(query, self.conn)
        
        if len(df) > 0:
            print("✅ Resultados:")
            print(tabulate(df, headers='keys', tablefmt='grid', showindex=False))
            print(f"\nTotal de registros: {len(df)}")
        else:
            print("⚠️  No se encontraron resultados")
        
        return df
    
    def query_1_all_systems(self):
        """Consulta 1: Obtener todos los sistemas estelares con su información básica"""
        query = """
        SELECT 
            s.hostname AS "Sistema Estelar",
            s.sy_pnum AS "N° Planetas",
            ROUND(s.sy_dist, 2) AS "Distancia (pc)",
            ROUND(s.sy_vmag, 2) AS "Magnitud V",
            ROUND(s.ra, 2) AS "RA (grados)",
            ROUND(s.dec, 2) AS "DEC (grados)"
        FROM sistemas_estelares s
        ORDER BY s.sy_dist ASC
        LIMIT 10;
        """
        return self.execute_query(query, "Top 10 Sistemas Estelares Más Cercanos")
    
    def query_2_planets_by_method(self):
        """Consulta 2: Contar exoplanetas por método de descubrimiento"""
        query = """
        SELECT 
            discoverymethod AS "Método de Descubrimiento",
            COUNT(*) AS "Cantidad de Planetas",
            ROUND(AVG(pl_rade), 2) AS "Radio Promedio (R⊕)",
            ROUND(AVG(pl_bmasse), 2) AS "Masa Promedio (M⊕)"
        FROM exoplanetas
        WHERE discoverymethod IS NOT NULL
        GROUP BY discoverymethod
        ORDER BY COUNT(*) DESC;
        """
        return self.execute_query(query, "Exoplanetas por Método de Descubrimiento")
    
    def query_3_stellar_characteristics(self):
        """Consulta 3: Características estelares promedio por tipo espectral"""
        query = """
        SELECT 
            SUBSTR(st_spectype, 1, 1) AS "Clase Espectral",
            COUNT(*) AS "N° Estrellas",
            ROUND(AVG(st_teff), 0) AS "Temp. Promedio (K)",
            ROUND(AVG(st_mass), 2) AS "Masa Promedio (M☉)",
            ROUND(AVG(st_rad), 2) AS "Radio Promedio (R☉)"
        FROM estrellas
        WHERE st_spectype IS NOT NULL
        GROUP BY SUBSTR(st_spectype, 1, 1)
        ORDER BY "Clase Espectral";
        """
        return self.execute_query(query, "Características Estelares por Tipo Espectral")
    
    def query_4_planet_star_correlation(self):
        """Consulta 4: Correlación entre características planetarias y estelares"""
        query = """
        SELECT 
            e.pl_name AS "Exoplaneta",
            e.hostname AS "Estrella",
            ROUND(e.pl_rade, 2) AS "Radio (R⊕)",
            ROUND(e.pl_bmasse, 2) AS "Masa (M⊕)",
            ROUND(e.pl_orbper, 2) AS "Período (días)",
            ROUND(s.st_teff, 0) AS "T* (K)",
            ROUND(s.st_mass, 2) AS "M* (M☉)"
        FROM exoplanetas e
        INNER JOIN estrellas s ON e.estrella_id = s.estrella_id
        WHERE e.pl_rade IS NOT NULL AND e.pl_bmasse IS NOT NULL
        ORDER BY e.pl_bmasse DESC
        LIMIT 10;
        """
        return self.execute_query(query, "Top 10 Exoplanetas Más Masivos con Características Estelares")
    
    def query_5_discoveries_by_year(self):
        """Consulta 5: Descubrimientos por año"""
        query = """
        SELECT 
            disc_year AS "Año",
            COUNT(*) AS "Planetas Descubiertos",
            GROUP_CONCAT(DISTINCT discoverymethod) AS "Métodos Utilizados"
        FROM exoplanetas
        WHERE disc_year IS NOT NULL
        GROUP BY disc_year
        ORDER BY disc_year DESC;
        """
        return self.execute_query(query, "Descubrimientos de Exoplanetas por Año")
    
    def query_6_habitable_zone(self):
        """Consulta 6: Planetas potencialmente en zona habitable"""
        query = """
        SELECT 
            e.pl_name AS "Exoplaneta",
            e.hostname AS "Estrella",
            ROUND(e.pl_eqt, 0) AS "Temp. Equilibrio (K)",
            ROUND(e.pl_rade, 2) AS "Radio (R⊕)",
            ROUND(e.pl_orbsmax, 3) AS "Semi-eje mayor (AU)",
            ROUND(s.st_teff, 0) AS "Temp. Estelar (K)",
            s.st_spectype AS "Tipo Espectral"
        FROM exoplanetas e
        INNER JOIN estrellas s ON e.estrella_id = s.estrella_id
        WHERE e.pl_eqt BETWEEN 200 AND 350  -- Zona habitable aproximada
          AND e.pl_rade BETWEEN 0.5 AND 2.0  -- Tamaño similar a la Tierra
        ORDER BY e.pl_eqt;
        """
        return self.execute_query(query, "Candidatos en Zona Habitable (Temperatura 200-350K)")
    
    def query_7_multiplanetary_systems(self):
        """Consulta 7: Sistemas multiplanetarios"""
        query = """
        SELECT 
            s.hostname AS "Sistema",
            s.sy_pnum AS "N° Planetas",
            ROUND(s.sy_dist, 2) AS "Distancia (pc)",
            COUNT(e.planeta_id) AS "Planetas en BD",
            GROUP_CONCAT(e.pl_name, ', ') AS "Nombres de Planetas"
        FROM sistemas_estelares s
        LEFT JOIN estrellas est ON s.sistema_id = est.sistema_id
        LEFT JOIN exoplanetas e ON est.estrella_id = e.estrella_id
        WHERE s.sy_pnum > 1
        GROUP BY s.hostname
        ORDER BY s.sy_pnum DESC;
        """
        return self.execute_query(query, "Sistemas Multiplanetarios")
    
    def query_8_facilities_performance(self):
        """Consulta 8: Instalaciones más productivas"""
        query = """
        SELECT 
            disc_facility AS "Instalación",
            COUNT(*) AS "Planetas Descubiertos",
            MIN(disc_year) AS "Primer Descubrimiento",
            MAX(disc_year) AS "Último Descubrimiento",
            GROUP_CONCAT(DISTINCT discoverymethod) AS "Métodos Usados"
        FROM exoplanetas
        WHERE disc_facility IS NOT NULL
        GROUP BY disc_facility
        ORDER BY COUNT(*) DESC;
        """
        return self.execute_query(query, "Instalaciones de Descubrimiento Más Productivas")
    
    def query_9_orbital_characteristics(self):
        """Consulta 9: Características orbitales extremas"""
        query = """
        SELECT 
            'Período más corto' AS "Categoría",
            pl_name AS "Planeta",
            ROUND(pl_orbper, 3) AS "Valor",
            'días' AS "Unidad"
        FROM exoplanetas
        WHERE pl_orbper IS NOT NULL
        ORDER BY pl_orbper ASC
        LIMIT 1
        
        UNION ALL
        
        SELECT 
            'Período más largo' AS "Categoría",
            pl_name AS "Planeta",
            ROUND(pl_orbper, 3) AS "Valor",
            'días' AS "Unidad"
        FROM exoplanetas
        WHERE pl_orbper IS NOT NULL
        ORDER BY pl_orbper DESC
        LIMIT 1
        
        UNION ALL
        
        SELECT 
            'Mayor excentricidad' AS "Categoría",
            pl_name AS "Planeta",
            ROUND(pl_orbeccen, 3) AS "Valor",
            'adimensional' AS "Unidad"
        FROM exoplanetas
        WHERE pl_orbeccen IS NOT NULL
        ORDER BY pl_orbeccen DESC
        LIMIT 1;
        """
        return self.execute_query(query, "Características Orbitales Extremas")
    
    def query_10_complete_system_info(self):
        """Consulta 10: Información completa de un sistema (ejemplo: TRAPPIST-1)"""
        query = """
        SELECT 
            s.hostname AS "Sistema",
            est.st_spectype AS "Tipo Estelar",
            ROUND(est.st_teff, 0) AS "Temp. Estrella (K)",
            ROUND(est.st_mass, 2) AS "Masa Estelar (M☉)",
            e.pl_name AS "Planeta",
            ROUND(e.pl_rade, 2) AS "Radio (R⊕)",
            ROUND(e.pl_orbper, 2) AS "Período (días)",
            ROUND(e.pl_eqt, 0) AS "Temp. Eq. (K)"
        FROM sistemas_estelares s
        INNER JOIN estrellas est ON s.sistema_id = est.sistema_id
        INNER JOIN exoplanetas e ON est.estrella_id = e.estrella_id
        WHERE s.hostname LIKE '%TRAPPIST%'
        ORDER BY e.pl_orbper;
        """
        return self.execute_query(query, "Información Completa del Sistema TRAPPIST-1")
    
    def run_all_queries(self):
        """Ejecuta todas las consultas de demostración"""
        print("\n" + "🌟" * 40)
        print("DEMOSTRACIÓN DE CONSULTAS SQL - BASE DE DATOS DE EXOPLANETAS")
        print("🌟" * 40)
        
        queries = [
            self.query_1_all_systems,
            self.query_2_planets_by_method,
            self.query_3_stellar_characteristics,
            self.query_4_planet_star_correlation,
            self.query_5_discoveries_by_year,
            self.query_6_habitable_zone,
            self.query_7_multiplanetary_systems,
            self.query_8_facilities_performance,
            self.query_9_orbital_characteristics,
            self.query_10_complete_system_info
        ]
        
        for i, query_func in enumerate(queries, 1):
            try:
                query_func()
            except Exception as e:
                print(f"\n❌ Error en consulta {i}: {e}")
        
        print("\n" + "=" * 80)
        print("✅ TODAS LAS CONSULTAS COMPLETADAS")
        print("=" * 80 + "\n")
    
    def close(self):
        """Cierra la conexión"""
        self.conn.close()


def main():
    """Función principal"""
    print("\n🚀 Iniciando motor de consultas SQL para exoplanetas...\n")
    
    engine = ExoplanetQueryEngine('exoplanetas.db')
    
    try:
        engine.run_all_queries()
    finally:
        engine.close()
    
    print("🔒 Conexión cerrada\n")


if __name__ == "__main__":
    main()
