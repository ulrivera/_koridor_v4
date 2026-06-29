# scripts/seed_db.py
import sys
from pathlib import Path

# Agregar raíz del proyecto al path para importar src/
sys.path.insert(0, str(Path(__file__).parent.parent))

import sqlite3
from datetime import date, timedelta
from src.cis.storage import init_db

def seed_db(db_path: Path):
    """Puebla la DB con datos de prueba reproducibles."""
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    
    # Limpiar datos previos
    conn.execute("DELETE FROM filter_results")
    conn.execute("DELETE FROM opportunities")
    conn.execute("DELETE FROM raw_signals")
    conn.execute("DELETE FROM hs_mapping_rules")
    
    # Insertar reglas HS de prueba
    conn.execute("""
        INSERT INTO hs_mapping_rules (sector, palabra_clave_o_patron, codigo_hs, fuente)
        VALUES 
        ('componentes_electronicos', 'HS 8471', '8471.30', 'manual'),
        ('componentes_electronicos', 'laptop', '8471.30', 'manual'),
        ('componentes_electronicos', '8471', '8471.30', 'manual')
    """)
    
    # Insertar señales de prueba
    today = date.today()
    
    # Señal 1: oportunidad válida (score alto)
    conn.execute("""
        INSERT INTO raw_signals (fuente, fecha, corredor, sector, valor, estado_calidad, fuentes_usadas, texto_origen)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "comtrade_8471",
        today.isoformat(),
        "china_pl",
        "componentes_electronicos",
        100.0,
        "ok",
        '["comtrade"]',
        "HS 8471, FOB 100, Qty 10"
    ))
    
    # Señal 2: flete del contenedor
    conn.execute("""
        INSERT INTO raw_signals (fuente, fecha, corredor, sector, valor, estado_calidad, fuentes_usadas, texto_origen)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "freightos_china_pl",
        today.isoformat(),
        "china_pl",
        "logistics",
        8418.61,
        "ok",
        '["freightos"]',
        "Flete contenedor CHN-POL"
    ))
    
    # Señal 3: oportunidad con señal vieja (>90 días, hard_block)
    old_date = (today - timedelta(days=100)).isoformat()
    conn.execute("""
        INSERT INTO raw_signals (fuente, fecha, corredor, sector, valor, estado_calidad, fuentes_usadas, texto_origen)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "comtrade_old",
        old_date,
        "china_pl",
        "componentes_electronicos",
        150.0,
        "ok",
        '["comtrade"]',
        "HS 8471, FOB 150, Qty 5"
    ))
    
    conn.commit()
    conn.close()
    
    print(f"✓ DB poblada en {db_path}")
    print("  - 3 raw_signals insertadas")
    print("  - 3 hs_mapping_rules insertadas")
    print("  - 1 flete de contenedor insertado")

if __name__ == "__main__":
    db_path = Path("data/cis.db")
    seed_db(db_path)