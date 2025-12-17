"""
Actualización de Base de Datos con Datos Reales de NASA Exoplanet Archive
Carga el archivo CSV descargado directamente en la base de datos
"""

import pandas as pd
import numpy as np
import sqlite3
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

class RealDataLoader:
    """Carga datos reales del CSV de NASA Exoplanet Archive"""
    
    def __init__(self, csv_path, db_path='exoplanetas_real.db'):
        self.csv_path = csv_path
        self.db_path = db_path
        self.conn = None
        self.cursor = None
        self.data = None
        
    def load_csv(self):
        """Carga el archivo CSV"""
        print("📥 Cargando archivo CSV...")
        print(f"   Fuente: {self.csv_path}\n")
        
        # Leer CSV ignorando las líneas de comentario
        self.data = pd.read_csv(self.csv_path, comment='#', low_memory=False)
        
        # Reemplazar NaN con None
        self.data = self.data.replace({np.nan: None})
        
        print(f"✅ CSV cargado exitosamente")
        print(f"   Total de registros: {len(self.data):,}")
        print(f"   Total de columnas: {len(self.data.columns)}\n")
        
        # Mostrar primeras columnas
        print("📋 Columnas disponibles (primeras 20):")
        for i, col in enumerate(self.data.columns[:20], 1):
            print(f"   {i}. {col}")
        print(f"   ... y {len(self.data.columns) - 20} más\n")
        
        return True
    
    def analyze_data(self):
        """Analiza el contenido del CSV"""
        print("🔍 Analizando datos...\n")
        
        # Contar valores únicos
        if 'hostname' in self.data.columns:
            unique_systems = self.data['hostname'].nunique()
            print(f"   Sistemas estelares únicos: {unique_systems:,}")
        
        if 'pl_name' in self.data.columns:
            unique_planets = self.data['pl_name'].nunique()
            print(f"   Planetas únicos: {unique_planets:,}")
        
        if 'discoverymethod' in self.data.columns:
            unique_methods = self.data['discoverymethod'].nunique()
            print(f"   Métodos de descubrimiento: {unique_methods}")
            
            # Mostrar distribución
            print("\n   Distribución por método:")
            method_counts = self.data['discoverymethod'].value_counts()
            for method, count in method_counts.head(10).items():
                if method:
                    print(f"      • {method}: {count:,} planetas")
        
        if 'disc_year' in self.data.columns:
            years = self.data['disc_year'].dropna()
            if len(years) > 0:
                print(f"\n   Rango de años: {int(years.min())} - {int(years.max())}")
        
        print()
        
    def connect_database(self):
        """Conecta a la base de datos"""
        print(f"🔌 Conectando a base de datos: {self.db_path}...")
        self.conn = sqlite3.connect(self.db_path)
        self.cursor = self.conn.cursor()
        print("✅ Conexión establecida\n")
    
    def create_schema(self):
        """Crea el esquema de la base de datos"""
        print("🏗️  Creando esquema de base de datos...\n")
        
        # Tabla: sistemas_estelares
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS sistemas_estelares (
            sistema_id INTEGER PRIMARY KEY AUTOINCREMENT,
            hostname TEXT UNIQUE NOT NULL,
            sy_snum INTEGER,
            sy_pnum INTEGER,
            sy_mnum INTEGER,
            sy_dist REAL,
            sy_vmag REAL,
            sy_kmag REAL,
            sy_gaiamag REAL,
            ra REAL,
            dec REAL,
            glat REAL,
            glon REAL,
            fecha_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        print("✅ Tabla 'sistemas_estelares' creada")
        
        # Tabla: estrellas
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS estrellas (
            estrella_id INTEGER PRIMARY KEY AUTOINCREMENT,
            sistema_id INTEGER NOT NULL,
            hostname TEXT NOT NULL,
            st_spectype TEXT,
            st_teff REAL,
            st_rad REAL,
            st_mass REAL,
            st_met REAL,
            st_logg REAL,
            st_lum REAL,
            st_age REAL,
            st_dens REAL,
            st_vsin REAL,
            st_rotp REAL,
            FOREIGN KEY (sistema_id) REFERENCES sistemas_estelares(sistema_id)
        )
        ''')
        print("✅ Tabla 'estrellas' creada")
        
        # Tabla: exoplanetas (extendida con más campos)
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS exoplanetas (
            planeta_id INTEGER PRIMARY KEY AUTOINCREMENT,
            estrella_id INTEGER NOT NULL,
            pl_name TEXT UNIQUE NOT NULL,
            discoverymethod TEXT,
            disc_year INTEGER,
            disc_facility TEXT,
            disc_telescope TEXT,
            disc_instrument TEXT,
            soltype TEXT,
            pl_controv_flag INTEGER,
            pl_refname TEXT,
            pl_orbper REAL,
            pl_orbsmax REAL,
            pl_rade REAL,
            pl_radj REAL,
            pl_bmasse REAL,
            pl_bmassj REAL,
            pl_orbeccen REAL,
            pl_orbincl REAL,
            pl_orblper REAL,
            pl_tranmid REAL,
            pl_tsystemref REAL,
            pl_imppar REAL,
            pl_trandur REAL,
            pl_trandep REAL,
            pl_ratdor REAL,
            pl_ratror REAL,
            pl_occdep REAL,
            pl_eqt REAL,
            pl_insol REAL,
            pl_dens REAL,
            ttv_flag INTEGER,
            pl_projobliq REAL,
            pl_trueobliq REAL,
            FOREIGN KEY (estrella_id) REFERENCES estrellas(estrella_id)
        )
        ''')
        print("✅ Tabla 'exoplanetas' creada")
        
        # Tabla: metodos_descubrimiento
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS metodos_descubrimiento (
            metodo_id INTEGER PRIMARY KEY AUTOINCREMENT,
            metodo_nombre TEXT UNIQUE NOT NULL,
            descripcion TEXT,
            planetas_descubiertos INTEGER DEFAULT 0
        )
        ''')
        print("✅ Tabla 'metodos_descubrimiento' creada")
        
        # Tabla: instalaciones
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS instalaciones (
            instalacion_id INTEGER PRIMARY KEY AUTOINCREMENT,
            instalacion_nombre TEXT UNIQUE NOT NULL,
            tipo TEXT,
            planetas_descubiertos INTEGER DEFAULT 0
        )
        ''')
        print("✅ Tabla 'instalaciones' creada")
        
        # Tabla: estadisticas
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS estadisticas_generales (
            estadistica_id INTEGER PRIMARY KEY AUTOINCREMENT,
            total_sistemas INTEGER,
            total_estrellas INTEGER,
            total_planetas INTEGER,
            total_metodos INTEGER,
            total_instalaciones INTEGER,
            fecha_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        print("✅ Tabla 'estadisticas_generales' creada")
        
        # Crear índices
        print("\n🔍 Creando índices...")
        indices = [
            "CREATE INDEX IF NOT EXISTS idx_hostname ON sistemas_estelares(hostname)",
            "CREATE INDEX IF NOT EXISTS idx_estrella_sistema ON estrellas(sistema_id)",
            "CREATE INDEX IF NOT EXISTS idx_planeta_estrella ON exoplanetas(estrella_id)",
            "CREATE INDEX IF NOT EXISTS idx_discovery_method ON exoplanetas(discoverymethod)",
            "CREATE INDEX IF NOT EXISTS idx_disc_year ON exoplanetas(disc_year)",
            "CREATE INDEX IF NOT EXISTS idx_pl_name ON exoplanetas(pl_name)"
        ]
        
        for idx in indices:
            self.cursor.execute(idx)
        
        print("✅ Índices creados\n")
        self.conn.commit()
    
    def populate_database(self):
        """Pobla la base de datos con los datos del CSV"""
        print("💾 Poblando base de datos con datos reales...\n")
        
        # Contadores
        sistemas_count = 0
        estrellas_count = 0
        planetas_count = 0
        errores = 0
        
        # Mapeos de IDs
        sistema_ids = {}
        estrella_ids = {}
        
        total = len(self.data)
        
        for idx, row in self.data.iterrows():
            try:
                hostname = row.get('hostname')
                pl_name = row.get('pl_name')
                
                if not hostname or not pl_name:
                    continue
                
                # 1. Insertar o recuperar sistema estelar
                if hostname not in sistema_ids:
                    self.cursor.execute('''
                    INSERT OR IGNORE INTO sistemas_estelares 
                    (hostname, sy_snum, sy_pnum, sy_mnum, sy_dist, sy_vmag, 
                     sy_kmag, sy_gaiamag, ra, dec, glat, glon)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        hostname,
                        row.get('sy_snum'),
                        row.get('sy_pnum'),
                        row.get('sy_mnum'),
                        row.get('sy_dist'),
                        row.get('sy_vmag'),
                        row.get('sy_kmag'),
                        row.get('sy_gaiamag'),
                        row.get('ra'),
                        row.get('dec'),
                        row.get('glat'),
                        row.get('glon')
                    ))
                    
                    self.cursor.execute(
                        'SELECT sistema_id FROM sistemas_estelares WHERE hostname = ?',
                        (hostname,)
                    )
                    result = self.cursor.fetchone()
                    if result:
                        sistema_ids[hostname] = result[0]
                        sistemas_count += 1
                
                sistema_id = sistema_ids.get(hostname)
                if not sistema_id:
                    continue
                
                # 2. Insertar o recuperar estrella
                key = (hostname, sistema_id)
                if key not in estrella_ids:
                    self.cursor.execute('''
                    INSERT INTO estrellas 
                    (sistema_id, hostname, st_spectype, st_teff, st_rad, st_mass,
                     st_met, st_logg, st_lum, st_age, st_dens, st_vsin, st_rotp)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        sistema_id,
                        hostname,
                        row.get('st_spectype'),
                        row.get('st_teff'),
                        row.get('st_rad'),
                        row.get('st_mass'),
                        row.get('st_met'),
                        row.get('st_logg'),
                        row.get('st_lum'),
                        row.get('st_age'),
                        row.get('st_dens'),
                        row.get('st_vsin'),
                        row.get('st_rotp')
                    ))
                    
                    estrella_ids[key] = self.cursor.lastrowid
                    estrellas_count += 1
                
                estrella_id = estrella_ids.get(key)
                
                # 3. Insertar exoplaneta
                self.cursor.execute('''
                INSERT OR IGNORE INTO exoplanetas 
                (estrella_id, pl_name, discoverymethod, disc_year, disc_facility,
                 disc_telescope, disc_instrument, soltype, pl_controv_flag, pl_refname,
                 pl_orbper, pl_orbsmax, pl_rade, pl_radj, pl_bmasse, pl_bmassj,
                 pl_orbeccen, pl_orbincl, pl_orblper, pl_tranmid, pl_tsystemref,
                 pl_imppar, pl_trandur, pl_trandep, pl_ratdor, pl_ratror, pl_occdep,
                 pl_eqt, pl_insol, pl_dens, ttv_flag, pl_projobliq, pl_trueobliq)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    estrella_id,
                    pl_name,
                    row.get('discoverymethod'),
                    row.get('disc_year'),
                    row.get('disc_facility'),
                    row.get('disc_telescope'),
                    row.get('disc_instrument'),
                    row.get('soltype'),
                    row.get('pl_controv_flag'),
                    row.get('pl_refname'),
                    row.get('pl_orbper'),
                    row.get('pl_orbsmax'),
                    row.get('pl_rade'),
                    row.get('pl_radj'),
                    row.get('pl_bmasse'),
                    row.get('pl_bmassj'),
                    row.get('pl_orbeccen'),
                    row.get('pl_orbincl'),
                    row.get('pl_orblper'),
                    row.get('pl_tranmid'),
                    row.get('pl_tsystemref'),
                    row.get('pl_imppar'),
                    row.get('pl_trandur'),
                    row.get('pl_trandep'),
                    row.get('pl_ratdor'),
                    row.get('pl_ratror'),
                    row.get('pl_occdep'),
                    row.get('pl_eqt'),
                    row.get('pl_insol'),
                    row.get('pl_dens'),
                    row.get('ttv_flag'),
                    row.get('pl_projobliq'),
                    row.get('pl_trueobliq')
                ))
                
                planetas_count += 1
                
                # Actualizar métodos e instalaciones
                if row.get('discoverymethod'):
                    self.cursor.execute('''
                    INSERT OR IGNORE INTO metodos_descubrimiento (metodo_nombre)
                    VALUES (?)
                    ''', (row.get('discoverymethod'),))
                
                if row.get('disc_facility'):
                    self.cursor.execute('''
                    INSERT OR IGNORE INTO instalaciones (instalacion_nombre)
                    VALUES (?)
                    ''', (row.get('disc_facility'),))
                
                # Commit cada 1000 registros
                if (idx + 1) % 1000 == 0:
                    self.conn.commit()
                    pct = ((idx + 1) / total) * 100
                    print(f"   Progreso: {idx + 1:,}/{total:,} ({pct:.1f}%)")
                
            except Exception as e:
                errores += 1
                if errores < 5:  # Solo mostrar primeros 5 errores
                    print(f"   ⚠️  Error en fila {idx}: {e}")
        
        # Commit final
        self.conn.commit()
        
        print(f"\n✅ Base de datos poblada exitosamente:")
        print(f"   • Sistemas estelares: {sistemas_count:,}")
        print(f"   • Estrellas: {estrellas_count:,}")
        print(f"   • Exoplanetas: {planetas_count:,}")
        if errores > 0:
            print(f"   ⚠️  Errores encontrados: {errores}")
        print()
    
    def update_statistics(self):
        """Actualiza estadísticas"""
        print("📊 Actualizando estadísticas...")
        
        stats = {
            'sistemas': self.cursor.execute('SELECT COUNT(*) FROM sistemas_estelares').fetchone()[0],
            'estrellas': self.cursor.execute('SELECT COUNT(*) FROM estrellas').fetchone()[0],
            'planetas': self.cursor.execute('SELECT COUNT(*) FROM exoplanetas').fetchone()[0],
            'metodos': self.cursor.execute('SELECT COUNT(*) FROM metodos_descubrimiento').fetchone()[0],
            'instalaciones': self.cursor.execute('SELECT COUNT(*) FROM instalaciones').fetchone()[0]
        }
        
        self.cursor.execute('''
        INSERT INTO estadisticas_generales 
        (total_sistemas, total_estrellas, total_planetas, total_metodos, total_instalaciones)
        VALUES (?, ?, ?, ?, ?)
        ''', (stats['sistemas'], stats['estrellas'], stats['planetas'],
              stats['metodos'], stats['instalaciones']))
        
        self.conn.commit()
        print("✅ Estadísticas actualizadas\n")
        
        return stats
    
    def generate_summary(self, stats):
        """Genera resumen final"""
        print("=" * 80)
        print("📊 RESUMEN DE BASE DE DATOS - DATOS REALES NASA")
        print("=" * 80)
        print(f"\n🗄️  Base de datos: {self.db_path}")
        print(f"📅 Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🌐 Fuente: NASA Exoplanet Archive")
        print(f"📁 Archivo CSV: {self.csv_path}")
        
        print("\n" + "-" * 80)
        print("ESTADÍSTICAS FINALES")
        print("-" * 80)
        print(f"  Sistemas Estelares:  {stats['sistemas']:,}")
        print(f"  Estrellas:           {stats['estrellas']:,}")
        print(f"  Exoplanetas:         {stats['planetas']:,}")
        print(f"  Métodos:             {stats['metodos']:,}")
        print(f"  Instalaciones:       {stats['instalaciones']:,}")
        print("-" * 80)
        
        # Top métodos
        print("\n🔍 TOP 10 MÉTODOS DE DESCUBRIMIENTO:")
        self.cursor.execute('''
        SELECT discoverymethod, COUNT(*) as cantidad
        FROM exoplanetas
        WHERE discoverymethod IS NOT NULL
        GROUP BY discoverymethod
        ORDER BY cantidad DESC
        LIMIT 10
        ''')
        for i, (metodo, cantidad) in enumerate(self.cursor.fetchall(), 1):
            print(f"  {i:2d}. {metodo:30s} {cantidad:>6,} planetas")
        
        # Años
        print("\n📅 DESCUBRIMIENTOS POR DÉCADA:")
        self.cursor.execute('''
        SELECT 
            CAST(disc_year/10 AS INTEGER)*10 as decada,
            COUNT(*) as cantidad
        FROM exoplanetas
        WHERE disc_year IS NOT NULL
        GROUP BY decada
        ORDER BY decada DESC
        LIMIT 5
        ''')
        for decada, cantidad in self.cursor.fetchall():
            print(f"  {decada}s: {cantidad:>6,} planetas")
        
        print("\n" + "=" * 80)
        print("✅ CARGA COMPLETA DE DATOS REALES")
        print("=" * 80 + "\n")
    
    def close(self):
        """Cierra conexión"""
        if self.conn:
            self.conn.close()
            print("🔒 Conexión cerrada\n")
    
    def build(self):
        """Ejecuta todo el proceso"""
        try:
            print("\n" + "=" * 80)
            print("🚀 CARGANDO DATOS REALES DEL NASA EXOPLANET ARCHIVE")
            print("=" * 80 + "\n")
            
            self.load_csv()
            self.analyze_data()
            self.connect_database()
            self.create_schema()
            self.populate_database()
            stats = self.update_statistics()
            self.generate_summary(stats)
            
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
    csv_path = '/mnt/user-data/uploads/PS_2025_11_21_12_37_33.csv'
    db_path = '/home/claude/exoplanetas_real.db'
    
    loader = RealDataLoader(csv_path, db_path)
    success = loader.build()
    
    if success:
        print("✨ ¡Proceso completado exitosamente!")
        print(f"📁 Base de datos guardada en: {db_path}\n")
    else:
        print("❌ El proceso falló\n")


if __name__ == "__main__":
    main()
