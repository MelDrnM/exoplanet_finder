"""
Limpieza de Datos de la Base de Datos de Exoplanetas
Proyecto: Análisis sobre los exoplanetas encontrados y los sistemas planetarios que los contienen
Autor: Melinda Duran Michaels
Asesor: Victor Andres Hernandez Arias

Este script realiza limpieza y normalización de datos en exoplanetas_real.db:
- Elimina duplicados
- Maneja valores nulos y outliers
- Normaliza datos inconsistentes
- Valida integridad referencial
- Genera reporte de limpieza
"""

import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')


class ExoplanetDataCleaner:
    """Limpiador de datos para la base de datos de exoplanetas"""

    def __init__(self, db_path='exoplanetas_real.db', backup=True):
        self.db_path = db_path
        self.backup_path = db_path.replace('.db', '_backup.db') if backup else None
        self.conn = None
        self.cursor = None
        self.cleaning_report = {
            'duplicados_eliminados': 0,
            'valores_nulos_corregidos': 0,
            'outliers_encontrados': 0,
            'registros_invalidos': 0,
            'total_antes': 0,
            'total_despues': 0
        }

    def connect(self):
        """Conecta a la base de datos"""
        print("🔌 Conectando a la base de datos...")
        self.conn = sqlite3.connect(self.db_path)
        self.cursor = self.conn.cursor()
        print(f"✅ Conexión establecida: {self.db_path}\n")

    def create_backup(self):
        """Crea una copia de seguridad de la base de datos"""
        if not self.backup_path:
            return

        print("💾 Creando copia de seguridad...")
        import shutil
        shutil.copy2(self.db_path, self.backup_path)
        print(f"✅ Backup creado: {self.backup_path}\n")

    def get_initial_stats(self):
        """Obtiene estadísticas iniciales"""
        print("📊 Estadísticas iniciales de la base de datos:")
        print("-" * 80)

        stats = {}
        tables = ['sistemas_estelares', 'estrellas', 'exoplanetas',
                  'metodos_descubrimiento', 'instalaciones']

        for table in tables:
            count = self.cursor.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
            stats[table] = count
            print(f"  {table:30s}: {count:>8,} registros")

        self.cleaning_report['total_antes'] = stats.get('exoplanetas', 0)
        print("-" * 80 + "\n")
        return stats

    def remove_duplicate_planets(self):
        """Elimina planetas duplicados basándose en pl_name"""
        print("🔍 Buscando y eliminando planetas duplicados...")

        # Encontrar duplicados
        query = """
        SELECT pl_name, COUNT(*) as cnt
        FROM exoplanetas
        GROUP BY pl_name
        HAVING COUNT(*) > 1
        """

        df_duplicates = pd.read_sql_query(query, self.conn)

        if len(df_duplicates) > 0:
            print(f"   ⚠️  Encontrados {len(df_duplicates)} nombres de planetas duplicados")

            for _, row in df_duplicates.iterrows():
                pl_name = row['pl_name']

                # Mantener el registro más completo (con menos NULLs)
                self.cursor.execute("""
                SELECT planeta_id,
                       (CASE WHEN pl_rade IS NOT NULL THEN 1 ELSE 0 END +
                        CASE WHEN pl_bmasse IS NOT NULL THEN 1 ELSE 0 END +
                        CASE WHEN pl_orbper IS NOT NULL THEN 1 ELSE 0 END +
                        CASE WHEN pl_eqt IS NOT NULL THEN 1 ELSE 0 END +
                        CASE WHEN pl_dens IS NOT NULL THEN 1 ELSE 0 END) as completeness
                FROM exoplanetas
                WHERE pl_name = ?
                ORDER BY completeness DESC
                """, (pl_name,))

                results = self.cursor.fetchall()

                # Mantener el primero (más completo), eliminar los demás
                ids_to_keep = results[0][0]
                ids_to_delete = [r[0] for r in results[1:]]

                for pid in ids_to_delete:
                    self.cursor.execute('DELETE FROM exoplanetas WHERE planeta_id = ?', (pid,))
                    self.cleaning_report['duplicados_eliminados'] += 1

            self.conn.commit()
            print(f"✅ Eliminados {self.cleaning_report['duplicados_eliminados']} registros duplicados\n")
        else:
            print("✅ No se encontraron duplicados\n")

    def remove_duplicate_systems(self):
        """Elimina sistemas estelares duplicados"""
        print("🔍 Buscando sistemas estelares duplicados...")

        query = """
        SELECT hostname, COUNT(*) as cnt
        FROM sistemas_estelares
        GROUP BY hostname
        HAVING COUNT(*) > 1
        """

        df_duplicates = pd.read_sql_query(query, self.conn)

        if len(df_duplicates) > 0:
            print(f"   ⚠️  Encontrados {len(df_duplicates)} sistemas duplicados")

            for _, row in df_duplicates.iterrows():
                hostname = row['hostname']

                # Mantener el más completo
                self.cursor.execute("""
                SELECT sistema_id,
                       (CASE WHEN sy_dist IS NOT NULL THEN 1 ELSE 0 END +
                        CASE WHEN sy_vmag IS NOT NULL THEN 1 ELSE 0 END +
                        CASE WHEN sy_pnum IS NOT NULL THEN 1 ELSE 0 END) as completeness
                FROM sistemas_estelares
                WHERE hostname = ?
                ORDER BY completeness DESC
                """, (hostname,))

                results = self.cursor.fetchall()
                ids_to_keep = results[0][0]
                ids_to_delete = [r[0] for r in results[1:]]

                # Actualizar referencias antes de eliminar
                for sid in ids_to_delete:
                    self.cursor.execute(
                        'UPDATE estrellas SET sistema_id = ? WHERE sistema_id = ?',
                        (ids_to_keep, sid)
                    )
                    self.cursor.execute(
                        'DELETE FROM sistemas_estelares WHERE sistema_id = ?',
                        (sid,)
                    )

            self.conn.commit()
            print(f"✅ Sistemas duplicados consolidados\n")
        else:
            print("✅ No se encontraron sistemas duplicados\n")

    def remove_duplicate_stars(self):
        """Elimina estrellas duplicadas"""
        print("🔍 Buscando estrellas duplicadas...")

        query = """
        SELECT sistema_id, hostname, COUNT(*) as cnt
        FROM estrellas
        GROUP BY sistema_id, hostname
        HAVING COUNT(*) > 1
        """

        df_duplicates = pd.read_sql_query(query, self.conn)

        if len(df_duplicates) > 0:
            print(f"   ⚠️  Encontradas {len(df_duplicates)} estrellas duplicadas")

            for _, row in df_duplicates.iterrows():
                sistema_id = row['sistema_id']
                hostname = row['hostname']

                self.cursor.execute("""
                SELECT estrella_id,
                       (CASE WHEN st_teff IS NOT NULL THEN 1 ELSE 0 END +
                        CASE WHEN st_mass IS NOT NULL THEN 1 ELSE 0 END +
                        CASE WHEN st_rad IS NOT NULL THEN 1 ELSE 0 END) as completeness
                FROM estrellas
                WHERE sistema_id = ? AND hostname = ?
                ORDER BY completeness DESC
                """, (sistema_id, hostname))

                results = self.cursor.fetchall()
                ids_to_keep = results[0][0]
                ids_to_delete = [r[0] for r in results[1:]]

                # Actualizar referencias de exoplanetas
                for eid in ids_to_delete:
                    self.cursor.execute(
                        'UPDATE exoplanetas SET estrella_id = ? WHERE estrella_id = ?',
                        (ids_to_keep, eid)
                    )
                    self.cursor.execute(
                        'DELETE FROM estrellas WHERE estrella_id = ?',
                        (eid,)
                    )

            self.conn.commit()
            print(f"✅ Estrellas duplicadas consolidadas\n")
        else:
            print("✅ No se encontraron estrellas duplicadas\n")

    def handle_null_values(self):
        """Maneja valores nulos problemáticos"""
        print("🔧 Manejando valores nulos...")

        # Eliminar planetas sin nombre
        self.cursor.execute("DELETE FROM exoplanetas WHERE pl_name IS NULL OR pl_name = ''")
        deleted = self.cursor.rowcount
        if deleted > 0:
            print(f"   • Eliminados {deleted} planetas sin nombre")
            self.cleaning_report['registros_invalidos'] += deleted

        # Eliminar sistemas sin nombre
        self.cursor.execute("DELETE FROM sistemas_estelares WHERE hostname IS NULL OR hostname = ''")
        deleted = self.cursor.rowcount
        if deleted > 0:
            print(f"   • Eliminados {deleted} sistemas sin nombre")

        # Eliminar estrellas huérfanas (sin sistema válido)
        self.cursor.execute("""
        DELETE FROM estrellas
        WHERE sistema_id NOT IN (SELECT sistema_id FROM sistemas_estelares)
        """)
        deleted = self.cursor.rowcount
        if deleted > 0:
            print(f"   • Eliminadas {deleted} estrellas huérfanas")

        # Eliminar planetas huérfanos (sin estrella válida)
        self.cursor.execute("""
        DELETE FROM exoplanetas
        WHERE estrella_id NOT IN (SELECT estrella_id FROM estrellas)
        """)
        deleted = self.cursor.rowcount
        if deleted > 0:
            print(f"   • Eliminados {deleted} planetas huérfanos")

        self.conn.commit()
        print("✅ Valores nulos manejados\n")

    def detect_outliers(self):
        """Detecta y reporta outliers (no los elimina, solo los marca)"""
        print("🔍 Detectando outliers en datos físicos...")

        outliers_found = []

        # Radio planetario sospechoso (> 30 R⊕ o < 0.1 R⊕)
        self.cursor.execute("""
        SELECT pl_name, pl_rade
        FROM exoplanetas
        WHERE pl_rade IS NOT NULL
          AND (pl_rade > 30 OR pl_rade < 0.1)
        """)
        radio_outliers = self.cursor.fetchall()
        if radio_outliers:
            outliers_found.extend(radio_outliers)
            print(f"   ⚠️  {len(radio_outliers)} planetas con radio sospechoso")

        # Masa planetaria sospechosa (> 13 MJ = ~4134 M⊕)
        self.cursor.execute("""
        SELECT pl_name, pl_bmasse
        FROM exoplanetas
        WHERE pl_bmasse IS NOT NULL
          AND pl_bmasse > 4134
        """)
        masa_outliers = self.cursor.fetchall()
        if masa_outliers:
            outliers_found.extend(masa_outliers)
            print(f"   ⚠️  {len(masa_outliers)} planetas con masa sospechosa (>13 MJ)")

        # Temperatura negativa o extremadamente alta
        self.cursor.execute("""
        SELECT pl_name, pl_eqt
        FROM exoplanetas
        WHERE pl_eqt IS NOT NULL
          AND (pl_eqt < 0 OR pl_eqt > 5000)
        """)
        temp_outliers = self.cursor.fetchall()
        if temp_outliers:
            outliers_found.extend(temp_outliers)
            print(f"   ⚠️  {len(temp_outliers)} planetas con temperatura extrema")

        # Densidad sospechosa (< 0.01 o > 50 g/cm³)
        self.cursor.execute("""
        SELECT pl_name, pl_dens
        FROM exoplanetas
        WHERE pl_dens IS NOT NULL
          AND (pl_dens < 0.01 OR pl_dens > 50)
        """)
        dens_outliers = self.cursor.fetchall()
        if dens_outliers:
            outliers_found.extend(dens_outliers)
            print(f"   ⚠️  {len(dens_outliers)} planetas con densidad extrema")

        self.cleaning_report['outliers_encontrados'] = len(outliers_found)

        if outliers_found:
            print(f"\n   ℹ️  Total de {len(outliers_found)} outliers detectados (no eliminados)")
            print("   💡 Estos valores pueden ser válidos - revisar manualmente si es necesario\n")
        else:
            print("✅ No se detectaron outliers significativos\n")

    def normalize_discovery_methods(self):
        """Normaliza nombres de métodos de descubrimiento"""
        print("🔧 Normalizando métodos de descubrimiento...")

        # Mapeo de variaciones comunes
        normalization_map = {
            'Transit': 'Transit',
            'Transiting': 'Transit',
            'Radial Velocity': 'Radial Velocity',
            'RV': 'Radial Velocity',
            'Imaging': 'Imaging',
            'Direct Imaging': 'Imaging',
            'Microlensing': 'Microlensing',
            'Microlens': 'Microlensing',
            'Transit Timing Variations': 'Transit Timing Variations',
            'TTV': 'Transit Timing Variations',
            'Astrometry': 'Astrometry',
            'Pulsar Timing': 'Pulsar Timing',
            'Orbital Brightness Modulation': 'Orbital Brightness Modulation',
            'Eclipse Timing Variations': 'Eclipse Timing Variations',
            'Pulsation Timing Variations': 'Pulsation Timing Variations',
            'Disk Kinematics': 'Disk Kinematics'
        }

        normalized_count = 0
        for old_name, new_name in normalization_map.items():
            if old_name != new_name:
                self.cursor.execute(
                    'UPDATE exoplanetas SET discoverymethod = ? WHERE discoverymethod = ?',
                    (new_name, old_name)
                )
                if self.cursor.rowcount > 0:
                    normalized_count += self.cursor.rowcount

        if normalized_count > 0:
            print(f"✅ Normalizados {normalized_count} métodos de descubrimiento\n")
        else:
            print("✅ Métodos de descubrimiento ya están normalizados\n")

        self.conn.commit()

    def validate_physical_constraints(self):
        """Valida restricciones físicas básicas"""
        print("🔬 Validando restricciones físicas...")

        issues_found = 0

        # Validar que el radio en Júpiter concuerde con el radio en Tierra (aprox.)
        # 1 RJ ≈ 11.2 R⊕
        self.cursor.execute("""
        SELECT COUNT(*)
        FROM exoplanetas
        WHERE pl_rade IS NOT NULL
          AND pl_radj IS NOT NULL
          AND ABS(pl_rade - pl_radj * 11.2) > pl_rade * 0.5
        """)
        inconsistent = self.cursor.fetchone()[0]
        if inconsistent > 0:
            print(f"   ⚠️  {inconsistent} planetas con radio inconsistente (R⊕ vs RJ)")
            issues_found += inconsistent

        # Validar que masa en Júpiter concuerde con masa en Tierra
        # 1 MJ ≈ 317.8 M⊕
        self.cursor.execute("""
        SELECT COUNT(*)
        FROM exoplanetas
        WHERE pl_bmasse IS NOT NULL
          AND pl_bmassj IS NOT NULL
          AND ABS(pl_bmasse - pl_bmassj * 317.8) > pl_bmasse * 0.5
        """)
        inconsistent = self.cursor.fetchone()[0]
        if inconsistent > 0:
            print(f"   ⚠️  {inconsistent} planetas con masa inconsistente (M⊕ vs MJ)")
            issues_found += inconsistent

        if issues_found == 0:
            print("✅ No se encontraron inconsistencias físicas significativas\n")
        else:
            print(f"   ℹ️  {issues_found} posibles inconsistencias - pueden ser errores de medición\n")

    def update_aggregate_tables(self):
        """Actualiza tablas de agregación"""
        print("📊 Actualizando tablas de agregación...")

        # Actualizar conteos en metodos_descubrimiento
        self.cursor.execute("""
        UPDATE metodos_descubrimiento
        SET planetas_descubiertos = (
            SELECT COUNT(*)
            FROM exoplanetas
            WHERE discoverymethod = metodos_descubrimiento.metodo_nombre
        )
        """)

        # Actualizar conteos en instalaciones
        self.cursor.execute("""
        UPDATE instalaciones
        SET planetas_descubiertos = (
            SELECT COUNT(*)
            FROM exoplanetas
            WHERE disc_facility = instalaciones.instalacion_nombre
        )
        """)

        # Actualizar estadísticas generales
        stats = {
            'sistemas': self.cursor.execute('SELECT COUNT(*) FROM sistemas_estelares').fetchone()[0],
            'estrellas': self.cursor.execute('SELECT COUNT(*) FROM estrellas').fetchone()[0],
            'planetas': self.cursor.execute('SELECT COUNT(*) FROM exoplanetas').fetchone()[0],
            'metodos': self.cursor.execute('SELECT COUNT(*) FROM metodos_descubrimiento').fetchone()[0],
            'instalaciones': self.cursor.execute('SELECT COUNT(*) FROM instalaciones').fetchone()[0]
        }

        # Limpiar estadísticas antiguas
        self.cursor.execute('DELETE FROM estadisticas_generales')

        # Insertar nuevas estadísticas
        self.cursor.execute("""
        INSERT INTO estadisticas_generales
        (total_sistemas, total_estrellas, total_planetas, total_metodos, total_instalaciones)
        VALUES (?, ?, ?, ?, ?)
        """, (stats['sistemas'], stats['estrellas'], stats['planetas'],
              stats['metodos'], stats['instalaciones']))

        self.conn.commit()
        print("✅ Tablas de agregación actualizadas\n")

        return stats

    def vacuum_database(self):
        """Optimiza y compacta la base de datos"""
        print("🗜️  Optimizando base de datos...")
        self.cursor.execute('VACUUM')
        self.cursor.execute('ANALYZE')
        self.conn.commit()
        print("✅ Base de datos optimizada\n")

    def generate_cleaning_report(self, final_stats):
        """Genera reporte de limpieza"""
        print("\n" + "=" * 80)
        print("📋 REPORTE DE LIMPIEZA DE DATOS")
        print("=" * 80)
        print(f"\n🗄️  Base de datos: {self.db_path}")
        print(f"📅 Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        if self.backup_path:
            print(f"💾 Backup: {self.backup_path}")

        print("\n" + "-" * 80)
        print("ACCIONES REALIZADAS")
        print("-" * 80)
        print(f"  Duplicados eliminados:        {self.cleaning_report['duplicados_eliminados']:>8}")
        print(f"  Registros inválidos:          {self.cleaning_report['registros_invalidos']:>8}")
        print(f"  Outliers detectados:          {self.cleaning_report['outliers_encontrados']:>8}")

        print("\n" + "-" * 80)
        print("ESTADÍSTICAS FINALES")
        print("-" * 80)
        print(f"  Sistemas Estelares:           {final_stats['sistemas']:>8,}")
        print(f"  Estrellas:                    {final_stats['estrellas']:>8,}")
        print(f"  Exoplanetas:                  {final_stats['planetas']:>8,}")
        print(f"  Métodos:                      {final_stats['metodos']:>8,}")
        print(f"  Instalaciones:                {final_stats['instalaciones']:>8,}")

        self.cleaning_report['total_despues'] = final_stats['planetas']

        print("\n" + "-" * 80)
        print("CAMBIOS EN TOTAL DE EXOPLANETAS")
        print("-" * 80)
        print(f"  Antes de limpieza:            {self.cleaning_report['total_antes']:>8,}")
        print(f"  Después de limpieza:          {self.cleaning_report['total_despues']:>8,}")
        diff = self.cleaning_report['total_antes'] - self.cleaning_report['total_despues']
        print(f"  Registros removidos:          {diff:>8,}")

        print("\n" + "=" * 80)
        print("✅ LIMPIEZA DE DATOS COMPLETADA")
        print("=" * 80 + "\n")

    def close(self):
        """Cierra la conexión"""
        if self.conn:
            self.conn.close()
            print("🔒 Conexión cerrada\n")

    def clean(self):
        """Ejecuta todo el proceso de limpieza"""
        try:
            print("\n" + "=" * 80)
            print("🚀 INICIANDO LIMPIEZA DE DATOS - EXOPLANETAS")
            print("=" * 80 + "\n")

            self.connect()
            self.create_backup()
            initial_stats = self.get_initial_stats()

            # Proceso de limpieza
            self.remove_duplicate_planets()
            self.remove_duplicate_systems()
            self.remove_duplicate_stars()
            self.handle_null_values()
            self.detect_outliers()
            self.normalize_discovery_methods()
            self.validate_physical_constraints()
            final_stats = self.update_aggregate_tables()
            self.vacuum_database()

            # Reporte final
            self.generate_cleaning_report(final_stats)

            return True

        except Exception as e:
            print(f"\n❌ ERROR: {e}")
            import traceback
            traceback.print_exc()
            return False

        finally:
            self.close()


def main():
    """Función principal"""
    db_path = '/home/mel/Documents/Diplomado/files/exoplanetas_real.db'

    print("\n" + "⚠️ " * 40)
    print("ADVERTENCIA: Este proceso modificará la base de datos")
    print("Se creará un backup automático antes de comenzar")
    print("⚠️ " * 40 + "\n")

    # Opción para confirmar
    response = input("¿Desea continuar con la limpieza? (s/n): ").strip().lower()

    if response == 's' or response == 'si' or response == 'sí' or response == 'yes' or response == 'y':
        cleaner = ExoplanetDataCleaner(db_path, backup=True)
        success = cleaner.clean()

        if success:
            print("✨ ¡Limpieza completada exitosamente!")
            print(f"📁 Base de datos limpia: {db_path}")
            print(f"💾 Backup disponible: {db_path.replace('.db', '_backup.db')}\n")
        else:
            print("❌ La limpieza falló\n")
    else:
        print("\n❌ Limpieza cancelada por el usuario\n")


if __name__ == "__main__":
    main()
