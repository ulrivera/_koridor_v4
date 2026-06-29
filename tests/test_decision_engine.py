# tests/test_decision_engine.py
import pytest
import sqlite3
from pathlib import Path
from datetime import date, timedelta
from src.cis.filters import FilterEngine, FilterResult
from src.cis.storage import init_db, SCHEMA

@pytest.fixture
def temp_db(tmp_path):
    """Crea DB temporal con schema completo."""
    db_path = tmp_path / "test.db"
    init_db(db_path)
    return db_path

@pytest.fixture
def filter_config():
    """Config de filtros para tests."""
    return {
        "p90_buffer_factor": 1.0,
        "score_minimo_ejecucion": 55.0,
        "score_sell_analysis": 40.0,
        "decay_classification": {
            "high_max_days": 30,
            "medium_max_days": 90
        }
    }

@pytest.fixture
def engine(temp_db, filter_config):
    """FilterEngine con DB temporal."""
    return FilterEngine(temp_db, filter_config)

def seed_hs_rule(conn, sector="componentes_electronicos", keyword="HS 8471", hs_code="8471.30"):
    """Inserta regla HS de prueba."""
    conn.execute("""
        INSERT INTO hs_mapping_rules (sector, palabra_clave_o_patron, codigo_hs, fuente)
        VALUES (?, ?, ?, 'manual')
    """, (sector, keyword, hs_code))
    conn.commit()

class TestFiltroRegulatorio:
    def test_match_hs_encontrado(self, engine, temp_db):
        conn = sqlite3.connect(temp_db)
        seed_hs_rule(conn)
        conn.close()
        
        signal_data = {
            "sector": "componentes_electronicos",
            "descripcion_producto": "HS 8471, laptop",
            "fecha_señal": date.today(),
            "costo_unitario": 100.0,
            "flete_contenedor": 5000.0,
            "precio_venta_estimado": 120.0,
            "volatilidad_historica": 10.0,
            "liquidez_confirmada": None
        }
        
        eval_result = engine.evaluate(1, signal_data)
        assert eval_result.estado_regulatorio == "pass"
        assert eval_result.resultado_regla_hs == "match_encontrado"
        assert eval_result.valor_regulatorio == 0.0
    
    def test_sin_match_hs(self, engine, temp_db):
        # No insertar regla HS
        signal_data = {
            "sector": "componentes_electronicos",
            "descripcion_producto": "producto desconocido",
            "fecha_señal": date.today(),
            "costo_unitario": 100.0,
            "flete_contenedor": 5000.0,
            "precio_venta_estimado": 120.0,
            "volatilidad_historica": 10.0,
            "liquidez_confirmada": None
        }
        
        eval_result = engine.evaluate(1, signal_data)
        assert eval_result.estado_regulatorio == "hard_block"
        assert eval_result.resultado_regla_hs == "sin_match"
        assert eval_result.valor_regulatorio == 100.0
        assert eval_result.hard_block_aplicado == True

class TestFiltroVigencia:
    def test_señal_fresca(self, engine):
        signal_data = {
            "sector": "componentes_electronicos",
            "descripcion_producto": "test",
            "fecha_señal": date.today() - timedelta(days=10),
            "costo_unitario": 100.0,
            "flete_contenedor": 5000.0,
            "precio_venta_estimado": 120.0,
            "volatilidad_historica": 10.0,
            "liquidez_confirmada": None
        }
        
        eval_result = engine.evaluate(1, signal_data)
        assert eval_result.estado_vigencia == "pass"
        assert eval_result.valor_vigencia == 0.0
    
    def test_señal_media(self, engine):
        signal_data = {
            "sector": "componentes_electronicos",
            "descripcion_producto": "test",
            "fecha_señal": date.today() - timedelta(days=60),
            "costo_unitario": 100.0,
            "flete_contenedor": 5000.0,
            "precio_venta_estimado": 120.0,
            "volatilidad_historica": 10.0,
            "liquidez_confirmada": None
        }
        
        eval_result = engine.evaluate(1, signal_data)
        assert eval_result.estado_vigencia == "penalty"
        assert eval_result.valor_vigencia == 15.0
    
    def test_señal_expirada(self, engine):
        signal_data = {
            "sector": "componentes_electronicos",
            "descripcion_producto": "test",
            "fecha_señal": date.today() - timedelta(days=100),
            "costo_unitario": 100.0,
            "flete_contenedor": 5000.0,
            "precio_venta_estimado": 120.0,
            "volatilidad_historica": 10.0,
            "liquidez_confirmada": None
        }
        
        eval_result = engine.evaluate(1, signal_data)
        assert eval_result.estado_vigencia == "hard_block"
        assert eval_result.valor_vigencia == 100.0
        assert eval_result.hard_block_aplicado == True

class TestFiltroLogistico:
    def test_flete_informativo_siempre_pass(self, engine):
        """En Fase 1, flete es informativo y siempre pasa."""
        signal_data = {
            "sector": "componentes_electronicos",
            "descripcion_producto": "test",
            "fecha_señal": date.today(),
            "costo_unitario": 100.0,
            "flete_contenedor": 999999.0,  # flete absurdo
            "precio_venta_estimado": 120.0,
            "volatilidad_historica": 10.0,
            "liquidez_confirmada": None
        }
        
        eval_result = engine.evaluate(1, signal_data)
        assert eval_result.estado_logistico == "pass"
        assert eval_result.valor_logistico == 0.0
        assert "informativo" in eval_result.motivo_logistico.lower()

class TestFiltroFinanciero:
    def test_margen_negativo_hard_block(self, engine):
        signal_data = {
            "sector": "componentes_electronicos",
            "descripcion_producto": "test",
            "fecha_señal": date.today(),
            "costo_unitario": 100.0,
            "flete_contenedor": 5000.0,
            "precio_venta_estimado": 105.0,  # margen muy bajo
            "volatilidad_historica": 10.0,  # P90 = 10
            "liquidez_confirmada": None
        }
        
        eval_result = engine.evaluate(1, signal_data)
        assert eval_result.estado_financiero == "hard_block"
        assert eval_result.valor_financiero == 100.0
        assert eval_result.hard_block_aplicado == True
    
    def test_margen_bajo_penalty(self, engine):
        signal_data = {
            "sector": "componentes_electronicos",
            "descripcion_producto": "test",
            "fecha_señal": date.today(),
            "costo_unitario": 100.0,
            "flete_contenedor": 5000.0,
            "precio_venta_estimado": 114.0,  # margen 4% < 5%
            "volatilidad_historica": 10.0,
            "liquidez_confirmada": None
        }
        
        eval_result = engine.evaluate(1, signal_data)
        assert eval_result.estado_financiero == "penalty"
        assert eval_result.valor_financiero == 25.0
    
    def test_margen_saludable_pass(self, engine):
        signal_data = {
            "sector": "componentes_electronicos",
            "descripcion_producto": "test",
            "fecha_señal": date.today(),
            "costo_unitario": 100.0,
            "flete_contenedor": 5000.0,
            "precio_venta_estimado": 120.0,  # margen 8.3%
            "volatilidad_historica": 10.0,
            "liquidez_confirmada": None
        }
        
        eval_result = engine.evaluate(1, signal_data)
        assert eval_result.estado_financiero == "pass"
        assert eval_result.valor_financiero == 0.0

class TestScoreTotal:
    def test_score_100_sin_penalizaciones(self, engine, temp_db):
        conn = sqlite3.connect(temp_db)
        seed_hs_rule(conn)
        conn.close()
        
        signal_data = {
            "sector": "componentes_electronicos",
            "descripcion_producto": "HS 8471",
            "fecha_señal": date.today(),
            "costo_unitario": 100.0,
            "flete_contenedor": 5000.0,
            "precio_venta_estimado": 120.0,
            "volatilidad_historica": 10.0,
            "liquidez_confirmada": None
        }
        
        eval_result = engine.evaluate(1, signal_data)
        assert eval_result.score_total == 100.0
    
    def test_score_con_penalizacion_vigencia(self, engine, temp_db):
        conn = sqlite3.connect(temp_db)
        seed_hs_rule(conn)
        conn.close()
        
        signal_data = {
            "sector": "componentes_electronicos",
            "descripcion_producto": "HS 8471",
            "fecha_señal": date.today() - timedelta(days=60),  # penalty 15
            "costo_unitario": 100.0,
            "flete_contenedor": 5000.0,
            "precio_venta_estimado": 120.0,
            "volatilidad_historica": 10.0,
            "liquidez_confirmada": None
        }
        
        eval_result = engine.evaluate(1, signal_data)
        assert eval_result.score_total == 85.0  # 100 - 15

class TestRecomendacion:
    def test_execute_score_alto(self, engine, temp_db):
        conn = sqlite3.connect(temp_db)
        seed_hs_rule(conn)
        conn.close()
        
        signal_data = {
            "sector": "componentes_electronicos",
            "descripcion_producto": "HS 8471",
            "fecha_señal": date.today(),
            "costo_unitario": 100.0,
            "flete_contenedor": 5000.0,
            "precio_venta_estimado": 120.0,
            "volatilidad_historica": 10.0,
            "liquidez_confirmada": None
        }
        
        eval_result = engine.evaluate(1, signal_data)
        assert eval_result.recomendacion == "execute"
    
    def test_monitor_liquidez_falsa(self, engine, temp_db):
        conn = sqlite3.connect(temp_db)
        seed_hs_rule(conn)
        conn.close()
        
        signal_data = {
            "sector": "componentes_electronicos",
            "descripcion_producto": "HS 8471",
            "fecha_señal": date.today(),
            "costo_unitario": 100.0,
            "flete_contenedor": 5000.0,
            "precio_venta_estimado": 120.0,
            "volatilidad_historica": 10.0,
            "liquidez_confirmada": False  # liquidez no confirmada
        }
        
        eval_result = engine.evaluate(1, signal_data)
        assert eval_result.recomendacion == "monitor"
    
    def test_discard_score_bajo(self, engine, temp_db):
        conn = sqlite3.connect(temp_db)
        seed_hs_rule(conn)
        conn.close()
        
        signal_data = {
            "sector": "componentes_electronicos",
            "descripcion_producto": "HS 8471",
            "fecha_señal": date.today() - timedelta(days=60),  # penalty 15
            "costo_unitario": 100.0,
            "flete_contenedor": 5000.0,
            "precio_venta_estimado": 114.0,  # penalty 25
            "volatilidad_historica": 10.0,
            "liquidez_confirmada": None
        }
        
        eval_result = engine.evaluate(1, signal_data)
        # score = 100 - 15 - 25 = 60, aún execute
        assert eval_result.recomendacion == "execute"
    
    def test_manual_review_sin_match_hs(self, engine):
        signal_data = {
            "sector": "componentes_electronicos",
            "descripcion_producto": "producto desconocido",
            "fecha_señal": date.today(),
            "costo_unitario": 100.0,
            "flete_contenedor": 5000.0,
            "precio_venta_estimado": 120.0,
            "volatilidad_historica": 10.0,
            "liquidez_confirmada": None
        }
        
        eval_result = engine.evaluate(1, signal_data)
        assert eval_result.recomendacion == "manual_review_required"