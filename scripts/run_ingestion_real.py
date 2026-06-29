from datetime import date
from pathlib import Path
from src.cis.storage import init_db
from src.cis.ingest.pipeline import IngestionPipeline
from src.cis.ingest.comtrade import ComtradeSource
from src.cis.ingest.yfinance_source import YFinanceSource
from src.cis.ingest.freightos_source import FreightosSource
from src.cis.ingest.gcaptain_source import GCaptainSource
from src.cis.ingest.splash247_source import Splash247Source


def main():
    db_path = Path("data/cis.db")
    init_db(db_path)
    
    # Fuentes estructuradas
    comtrade = ComtradeSource()
    yfinance = YFinanceSource(ticker_categories={
        "commodities": ["HG=F", "SI=F"],
        "shipping_proxy": ["ZIM", "SBLK"]
    })
    freightos = FreightosSource(db_path=db_path, dry_run=False)
    
    sources = [comtrade, yfinance, freightos]
    
    # Fuentes RSS (texto no estructurado)
    rss_sources = [
        GCaptainSource(min_relevance=2),
        Splash247Source(min_relevance=2)
    ]
    
    pipeline = IngestionPipeline(db_path, sources, rss_sources=rss_sources)
    
    pipeline.run(
        corredor="china_pl",
        sector="componentes_electronicos",
        fecha=date(2023, 1, 1),
        min_sources=1,
        max_std_dev=15.0
    )
    
    print(f"Ingesta completada para 2023-01-01")
    
    # Verificar resultados
    import sqlite3
    conn = sqlite3.connect(db_path)
    count = conn.execute("SELECT COUNT(*) FROM raw_signals").fetchone()[0]
    quality_logs = conn.execute("SELECT COUNT(*) FROM data_quality_logs").fetchone()[0]
    conn.close()
    
    print(f"Señales registradas: {count}")
    print(f"Logs de calidad: {quality_logs}")

if __name__ == "__main__":
    main()