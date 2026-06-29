import pytest
import sqlite3
from pathlib import Path
from datetime import date
from src.cis.filters import FilterEngine

@pytest.fixture
def db_with_hs_rules(tmp_path):
    db = tmp_path / "test.db"
    conn = sqlite3.connect(db)
    
    # Crear esquema mínimo
    conn.execute("""
        CREATE TABLE hs_mapping_rules (
            id INTEGER PRIMARY KEY,
            sector TEXT,
            palabra_clave_o_patron TEXT,
            codigo_hs TEXT,
            vigencia_hasta DATE
        )
    """)
    
    # Poblar con reglas de prueba
    conn.execute("""
        INSERT INTO hs_mapping_rules (sector, palabra_clave_o_patron, codigo_hs) VALUES
        ('componentes_electronicos', 'laptop', '8471'),
        ('componentes_electronicos', 'computer', '8471'),
        ('componentes_electronicos', 'processor', '8473')
    """)
    
    conn.commit()
    conn.close()
    return db

def test_hs_match_encontrado(db_with_hs_rules):
    engine = FilterEngine(db_with_hs_rules, {"p90_buffer_factor": 1.0})
    
    signal_data = {
        "sector": "componentes_electronicos",
        "descripcion_producto": "Laptop Dell XPS 15 con processor Intel i7",
        "fecha_señal": date.today(),
        "fecha_vigencia_oportunidad": date.today(),
        "costo_estimado": 1000.0,
        "precio_venta_estimado": 1500.0,
        "volatilidad_historica": 100.0,
        "liquidez_confirmada": None
    }
    
    evaluation = engine.evaluate(1, signal_data)
    
    assert evaluation.resultado_regla_hs == "match_encontrado"
    assert evaluation.estado_regulatorio == "pass"
    assert not evaluation.hard_block_aplicado

def test_hs_sin_match(db_with_hs_rules):
    engine = FilterEngine(db_with_hs_rules, {"p90_buffer_factor": 1.0})
    
    signal_data = {
        "sector": "componentes_electronicos",
        "descripcion_producto": "Zapatos deportivos Nike",  # No matchea con electronics
        "fecha_señal": date.today(),
        "fecha_vigencia_oportunidad": date.today(),
        "costo_estimado": 100.0,
        "precio_venta_estimado": 150.0,
        "volatilidad_historica": 10.0,
        "liquidez_confirmada": None
    }
    
    evaluation = engine.evaluate(2, signal_data)
    
    assert evaluation.resultado_regla_hs == "sin_match"
    assert evaluation.estado_regulatorio == "hard_block"
    assert evaluation.hard_block_aplicado
    assert evaluation.recomendacion == "manual_review_required"

def test_margen_negativo_con_colchon_p90(db_with_hs_rules):
    engine = FilterEngine(db_with_hs_rules, {"p90_buffer_factor": 1.0})
    
    signal_data = {
        "sector": "componentes_electronicos",
        "descripcion_producto": "Laptop con processor Intel",
        "fecha_señal": date.today(),
        "fecha_vigencia_oportunidad": date.today(),
        "costo_estimado": 1000.0,
        "precio_venta_estimado": 1050.0,  # Margen muy bajo
        "volatilidad_historica": 200.0,  # Colchón P90 alto
        "liquidez_confirmada": None
    }
    
    evaluation = engine.evaluate(3, signal_data)
    
    # costo_con_colchon = 1000 + 200 = 1200
    # margen = 1050 - 1200 = -150 (negativo)
    assert evaluation.estado_financiero == "hard_block"
    assert evaluation.hard_block_aplicado
    assert "Margen negativo" in evaluation.motivo_financiero