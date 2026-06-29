import httpx
import sqlite3
import json
from datetime import datetime, timedelta, date
from pathlib import Path
from dataclasses import dataclass
from typing import Optional
from .sources import DataSource, RawPricePoint

FREIGHTOS_URL = "https://ship.freightos.com/api/shippingCalculator"
CACHE_TTL_HOURS = 48

# Fixture actualizado con estructura real de la API
FIXTURE = {
    "response": {
        "estimatedFreightRates": {
            "numQuotes": "1",
            "mode": {
                "price": {
                    "min": {"moneyAmount": {"amount": "3262", "currency": "USD"}},
                    "max": {"moneyAmount": {"amount": "3554", "currency": "USD"}}
                },
                "transitTimes": {
                    "min": "17",
                    "max": "21",
                    "unit": "days"
                },
                "mode": "FCL"
            }
        }
    }
}

@dataclass
class FreightosRate:
    price_min_usd: float
    price_max_usd: float
    transit_min_days: int
    transit_max_days: int
    cached: bool

class FreightosSource(DataSource):
    def __init__(self, db_path: Path, dry_run: bool = False):
        self.db_path = db_path
        self.dry_run = dry_run
        self._init_cache_table()
    
    def _init_cache_table(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS freightos_cache (
                    cache_key TEXT PRIMARY KEY,
                    payload TEXT NOT NULL,
                    fetched_at TEXT NOT NULL
                )
            """)
    
    def _cache_key(self, origin: str, destination: str, loadtype: str) -> str:
        return f"{origin}|{destination}|{loadtype}"
    
    def _get_cached(self, key: str) -> Optional[dict]:
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT payload, fetched_at FROM freightos_cache WHERE cache_key = ?",
                (key,)
            ).fetchone()
        if not row:
            return None
        fetched_at = datetime.fromisoformat(row[1])
        if datetime.utcnow() - fetched_at > timedelta(hours=CACHE_TTL_HOURS):
            return None
        return json.loads(row[0])
    
    def _set_cache(self, key: str, payload: dict):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """INSERT OR REPLACE INTO freightos_cache
                   (cache_key, payload, fetched_at) VALUES (?, ?, ?)""",
                (key, json.dumps(payload), datetime.utcnow().isoformat())
            )
    
    def fetch_freightos_rate(
        self,
        origin: str = "Shanghai,China",
        destination: str = "Gdansk,Poland",
        loadtype: str = "container40",
        weight: int = 15000,
    ) -> FreightosRate:
        if self.dry_run:
            return self._parse(FIXTURE, cached=True)
        
        key = self._cache_key(origin, destination, loadtype)
        cached = self._get_cached(key)
        if cached:
            return self._parse(cached, cached=True)
        
        params = {
            "format": "json",
            "loadtype": loadtype,
            "weight": weight,
            "origin": origin,
            "destination": destination,
            "quantity": 1,
        }
        resp = httpx.get(FREIGHTOS_URL, params=params, timeout=15)
        resp.raise_for_status()
        payload = resp.json()
        self._set_cache(key, payload)
        return self._parse(payload, cached=False)
    
    @staticmethod
    def _parse(payload: dict, cached: bool) -> FreightosRate:
        # Navegar la estructura real: response → estimatedFreightRates → mode
        response = payload.get("response", payload)  # fallback si no hay wrapper
        rates = response["estimatedFreightRates"]
        mode = rates["mode"]
        
        # Los amounts vienen como strings dentro de moneyAmount
        price_min = float(mode["price"]["min"]["moneyAmount"]["amount"])
        price_max = float(mode["price"]["max"]["moneyAmount"]["amount"])
        
        # Transit times también vienen como strings
        transit_min = int(mode["transitTimes"]["min"])
        transit_max = int(mode["transitTimes"]["max"])
        
        return FreightosRate(
            price_min_usd=price_min,
            price_max_usd=price_max,
            transit_min_days=transit_min,
            transit_max_days=transit_max,
            cached=cached,
        )
    
    # Interfaz DataSource
    def fetch(self, corredor: str, sector: str, fecha: date) -> list[RawPricePoint]:
        corridor_ports = {
            "china_pl": {
                "origin": "Shanghai,China",
                "destination": "Gdansk,Poland"
            }
        }
        
        ports = corridor_ports.get(corredor)
        if not ports:
            return []
        
        try:
            rate = self.fetch_freightos_rate(
                origin=ports["origin"],
                destination=ports["destination"]
            )
            
            avg_price = (rate.price_min_usd + rate.price_max_usd) / 2
            
            return [RawPricePoint(
                fuente=f"freightos_{corredor}",
                fecha=fecha,
                corredor=corredor,
                sector=sector,
                valor=avg_price,
                texto_origen=f"Flete {ports['origin']}→{ports['destination']}: ${rate.price_min_usd}-${rate.price_max_usd}, tránsito {rate.transit_min_days}-{rate.transit_max_days} días, cached={rate.cached}"
            )]
        except Exception as e:
            print(f"Error en FreightosSource: {e}")
            return []