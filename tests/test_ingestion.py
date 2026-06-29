import pytest
import sqlite3
from datetime import date
from pathlib import Path
from src.cis.ingest.pipeline import IngestionPipeline
from src.cis.ingest.sources import DataSource, RawPricePoint
from src.cis.storage import init_db

class MockSource(DataSource):
    def __init__(self, name: str, valor: float, fail: bool = False):
        self.name = name
        self.valor = valor
        self.fail = fail

    def fetch(self, corredor: str, sector: str, fecha: date) -> list[RawPricePoint]:
        if self.fail:
            return []
        return [RawPricePoint(
            fuente=self.name,
            fecha=fecha,
            corredor=corredor,
            sector=sector,
            valor=self.valor
        )]

def test_data_unavailable(tmp_path):
    db = tmp_path / "test.db"
    init_db(db)  # Crea las tablas antes de correr el pipeline
    sources = [MockSource("s1", 100.0)]
    pipeline = IngestionPipeline(db, sources)
    pipeline.run("china_pl", "componentes_electronicos", date.today(), min_sources=2)

    conn = sqlite3.connect(db)
    row = conn.execute("SELECT estado_calidad FROM raw_signals LIMIT 1").fetchone()
    conn.close()
    assert row is not None
    assert row[0] == "data_unavailable"

def test_low_confidence(tmp_path):
    db = tmp_path / "test.db"
    init_db(db)
    sources = [
        MockSource("s1", 100.0),
        MockSource("s2", 200.0)  # 100% de desviación
    ]
    pipeline = IngestionPipeline(db, sources)
    pipeline.run("china_pl", "componentes_electronicos", date.today(), min_sources=2, max_std_dev=15.0)

    conn = sqlite3.connect(db)
    row = conn.execute("SELECT estado_calidad FROM raw_signals LIMIT 1").fetchone()
    conn.close()
    assert row is not None
    assert row[0] == "low_confidence"

def test_ok(tmp_path):
    db = tmp_path / "test.db"
    init_db(db)
    sources = [
        MockSource("s1", 100.0),
        MockSource("s2", 105.0)  # 5% de desviación
    ]
    pipeline = IngestionPipeline(db, sources)
    pipeline.run("china_pl", "componentes_electronicos", date.today(), min_sources=2, max_std_dev=15.0)

    conn = sqlite3.connect(db)
    row = conn.execute("SELECT estado_calidad FROM raw_signals LIMIT 1").fetchone()
    conn.close()
    assert row is not None
    assert row[0] == "ok"