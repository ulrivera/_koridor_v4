import sqlite3
from pathlib import Path
from datetime import date
from src.cis.storage import init_db
from src.cis.filters import FilterEngine

def main():
    db_path = Path("data/test_synthetic.db")
    init_db(db_path)
    
    # Poblar hs_mapping_rules
    conn = sqlite3.connect(db_path)
    conn.execute("""
        INSERT INTO hs_mapping_rules (sector, palabra_clave_o_patron, codigo_hs, fuente) VALUES
        ('componentes_electronicos', 'laptop', '8471', 'manual'),
        ('componentes_electronicos', 'processor', '8473', 'manual')
    """)
    
    # Insertar señal sintética
    conn.execute("""
        INSERT INTO raw_signals (fuente, fecha, corredor, sector, valor, estado_calidad, fuentes_usadas, texto_origen)
        VALUES ('synthetic', ?, 'china_pl', 'componentes_electronicos', 1000.0, 'ok', '["synthetic"]', 'Laptop con processor Intel')
    """, (date.today().isoformat(),))
    
    signal_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    
    # Crear oportunidad
    conn.execute("""
        INSERT INTO opportunities (raw_signal_id, corredor, sector, fecha_evaluacion, estado)
        VALUES (?, 'china_pl', 'componentes_electronicos', ?, 'evaluada')
    """, (signal_id, date.today().isoformat()))
    
    opp_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.commit()
    conn.close()
    
    # Evaluar
    engine = FilterEngine(db_path, {
        "p90_buffer_factor": 1.0,
        "score_minimo_ejecucion": 55.0,
        "decay_classification": {
            "high_max_days": 30,
            "medium_min_days": 31,
            "medium_max_days": 90
        }
    })
    
    signal_data = {
        "sector": "componentes_electronicos",
        "descripcion_producto": "Laptop con processor Intel",
        "fecha_señal": date.today(),
        "fecha_vigencia_oportunidad": date.today(),
        "costo_estimado": 1000.0,
        "precio_venta_estimado": 1500.0,  # Margen 50%
        "volatilidad_historica": 100.0,
        "liquidez_confirmada": None
    }
    
    evaluation = engine.evaluate(opp_id, signal_data)
    engine.persist_evaluation(evaluation)
    
    print(f"Score total: {evaluation.score_total}")
    print(f"Recomendación: {evaluation.recomendacion}")
    print(f"Hard block: {evaluation.hard_block_aplicado}")
    print(f"HS match: {evaluation.resultado_regla_hs}")
    print(f"Motivo regulatorio: {evaluation.motivo_regulatorio}")
    print(f"Motivo financiero: {evaluation.motivo_financiero}")

if __name__ == "__main__":
    main()