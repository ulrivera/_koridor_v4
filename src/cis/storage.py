import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS raw_signals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fuente TEXT NOT NULL,
    fecha DATE NOT NULL,
    corredor TEXT NOT NULL,
    sector TEXT NOT NULL,
    valor REAL NOT NULL,
    estado_calidad TEXT NOT NULL CHECK(estado_calidad IN ('ok','low_confidence','data_unavailable')),
    fuentes_usadas TEXT NOT NULL,  -- JSON array
    desviacion_estandar REAL,
    texto_origen TEXT
);

CREATE TABLE IF NOT EXISTS opportunities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    raw_signal_id INTEGER NOT NULL REFERENCES raw_signals(id),
    corredor TEXT NOT NULL,
    sector TEXT NOT NULL,
    fecha_evaluacion DATE NOT NULL,
    mitigaciones_aplicadas TEXT,
    estado TEXT NOT NULL DEFAULT 'pendiente' CHECK(estado IN ('pendiente','evaluada'))
);

CREATE TABLE IF NOT EXISTS filter_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    opportunity_id INTEGER NOT NULL REFERENCES opportunities(id),
    estado_regulatorio TEXT NOT NULL CHECK(estado_regulatorio IN ('pass','penalty','hard_block')),
    valor_regulatorio REAL NOT NULL DEFAULT 0,
    estado_vigencia TEXT NOT NULL CHECK(estado_vigencia IN ('pass','penalty','hard_block')),
    valor_vigencia REAL NOT NULL DEFAULT 0,
    estado_logistico TEXT NOT NULL CHECK(estado_logistico IN ('pass','penalty','hard_block')),
    valor_logistico REAL NOT NULL DEFAULT 0,
    estado_financiero TEXT NOT NULL CHECK(estado_financiero IN ('pass','penalty','hard_block')),
    valor_financiero REAL NOT NULL DEFAULT 0,
    score_total REAL NOT NULL,
    colchon_p90_aplicado REAL,
    resultado_regla_hs TEXT NOT NULL CHECK(resultado_regla_hs IN ('match_encontrado','sin_match')),
    resultado_chequeo_liquidez TEXT CHECK(resultado_chequeo_liquidez IN ('confirmado','no_confirmado','no_aplica')),
    recomendacion TEXT NOT NULL CHECK(recomendacion IN ('execute','sell_analysis','monitor','discard','manual_review_required')),
    hard_block_aplicado INTEGER NOT NULL DEFAULT 0 CHECK(hard_block_aplicado IN (0,1)),
    motivo_hard_block TEXT
);

CREATE TABLE IF NOT EXISTS validated_opportunities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    opportunity_id INTEGER NOT NULL REFERENCES opportunities(id),
    fecha_ejecucion DATE,
    costo_estimado REAL,
    costo_real REAL,
    margen_real REAL,
    resultado TEXT CHECK(resultado IN ('rentable','no_rentable','descartado')),
    notas TEXT
);

CREATE TABLE IF NOT EXISTS data_quality_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    raw_signal_id INTEGER REFERENCES raw_signals(id),
    motivo TEXT NOT NULL CHECK(motivo IN ('triangulacion_fallida','desviacion_alta','fuente_no_disponible','otro')),
    detalle TEXT,
    fecha DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS hs_mapping_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sector TEXT NOT NULL,
    palabra_clave_o_patron TEXT NOT NULL,
    codigo_hs TEXT NOT NULL,
    excepcion INTEGER NOT NULL DEFAULT 0 CHECK(excepcion IN (0,1)),
    nota_excepcion TEXT,
    vigencia_hasta DATE,
    fuente TEXT NOT NULL CHECK(fuente IN ('TARIC','SisArm','manual','otra'))
);

CREATE INDEX IF NOT EXISTS idx_raw_signals_fecha ON raw_signals(fecha);
CREATE INDEX IF NOT EXISTS idx_raw_signals_corredor ON raw_signals(corredor);
CREATE INDEX IF NOT EXISTS idx_raw_signals_estado_calidad ON raw_signals(estado_calidad);
CREATE INDEX IF NOT EXISTS idx_opportunities_fecha ON opportunities(fecha_evaluacion);
CREATE INDEX IF NOT EXISTS idx_filter_results_recomendacion ON filter_results(recomendacion);
"""

def init_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.executescript(SCHEMA)
    conn.close()