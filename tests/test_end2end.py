import sqlite3
from datetime import date, timedelta
from pathlib import Path
import sys

sys.path.insert(0, str(Path(file).parent.parent))
from src.cis.storage import init_db
from src.cis.decision_engine import procesar_senales_ok
from src.cis.briefing import generar_fichas_score_alto
def test_e2e_ficha_generada():
    """Una señal fresca con match HS debe generar ficha con score ≥ 55."""
db_path = Path("data/test_e2e.db")
# Limpiar DB de test
if db_path.exists():
    db_path.unlink()

init_db(db_path)

# Insertar señal fresca (hoy) con match HS
conn = sqlite3.connect(db_path)
hoy = date.today().isoformat()

# Insertar regla HS para el test
conn.execute("""
    INSERT INTO hs_mapping_rules (sector, palabra_clave_o_patron, codigo_hs, excepcion, fuente)
    VALUES ('componentes_electronicos', '8471', '8471', 0, 'TEST')
""")

# Insertar señal fresca con texto que matchea
conn.execute("""
    INSERT INTO raw_signals (fuente, fecha, corredor, sector, valor, estado_calidad, texto_origen)
    VALUES ('comtrade_8471', ?, 'china_pl', 'componentes_electronicos', 100.0, 'ok', 'HS 8471, FOB 1000, Qty 10')
""")

# Insertar flete (Freightos)
conn.execute("""
    INSERT INTO raw_signals (fuente, fecha, corredor, sector, valor, estado_calidad, texto_origen)
    VALUES ('freightos_china_pl', ?, 'china_pl', 'componentes_electronicos', 500.0, 'ok', 'Flete Shanghai-Gdansk')
""")

conn.commit()
conn.close()

# Config de filtros
filter_config = {
    "decay_classification": {
        "high_max_days": 30,
        "medium_min_days": 31,
        "medium_max_days": 90
    },
    "p90_buffer_factor": 1.10,
    "score_minimo_ejecucion": 55,
    "score_sell_analysis": 40
}

# Ejecutar motor de filtros
evaluaciones = procesar_senales_ok(db_path, filter_config)

assert len(evaluaciones) == 1, f"Esperaba 1 evaluación, obtuve {len(evaluaciones)}"

eval_result = evaluaciones[0]

# Verificar que NO tiene hard_block (señal fresca + match HS)
assert not eval_result.hard_block_aplicado, f"Señal fresca no debería tener hard_block: {eval_result.motivo_hard_block}"

# Verificar score ≥ 55
assert eval_result.score_total >= 55, f"Score {eval_result.score_total} < 55"

# Verificar recomendación execute
assert eval_result.recomendacion == "execute", f"Recomendación {eval_result.recomendacion} != execute"

# Generar fichas
fichas = generar_fichas_score_alto(db_path, score_min=55)

assert len(fichas) == 1, f"Esperaba 1 ficha, obtuve {len(fichas)}"

# Verificar que el archivo existe
ficha_path = Path("data/fichas/oportunidad_1.md")
assert ficha_path.exists(), f"Ficha no generada en {ficha_path}"

# Leer y verificar contenido
contenido = ficha_path.read_text()
assert "Ficha de Oportunidad 1" in contenido
assert "Score total: 100.0" in contenido or "Score total: 90.0" in contenido  # depende del colchón P90
assert "execute" in contenido

print(f"✓ Test pasado: señal fresca generó ficha con score {eval_result.score_total}")
print(f"✓ Ficha generada en: {ficha_path}")

# Limpiar
db_path.unlink()
if ficha_path.exists():
    ficha_path.unlink()

if name == "main":
    test_e2e_ficha_generada()  
