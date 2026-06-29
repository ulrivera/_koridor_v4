# src/cis/ingest/gcaptain_source.py
import feedparser
from dataclasses import dataclass
from datetime import datetime

RSS_URL = "https://feeds.feedburner.com/gcaptain"

KEYWORDS_SHIPPING_GLOBAL = [
    # Rutas y puertos clave
    "china", "shanghai", "ningbo", "shenzhen", "qingdao",
    "poland", "gdansk", "gdynia", "baltic", "europe",
    "asia", "far east", "asia-europe", "asia europe",
    
    # Disrupciones y congestión
    "congestion", "delay", "disruption", "diversion", "reroute",
    "blank sailing", "capacity", "rollover", "demurrage", "detention",
    
    # Regulación y aranceles
    "tariff", "sanction", "regulation", "customs", "duty",
    "trade war", "embargo", "restriction",
    
    # Costos logísticos
    "freight rate", "shipping rate", "container rate", "fcl", "lcl",
    "surcharges", "baf", "caf", "peak season",
    
    # Navieras y alianzas
    "cma cgm", "msc", "cosco", "evergreen", "yang ming", "hapag-lloyd", "maersk",
    "one", "zim", "hmm",
    
    # Canales críticos
    "suez", "panama", "canal", "red sea", "bab el-mandeb", "malacca",
    
    # Eventos macro
    "strike", "labor", "port congestion", "terminal", "berth"
]

@dataclass
class GCaptainEntry:
    title: str
    summary: str
    published: datetime
    link: str
    relevance_score: int  # nro de keywords encontradas

class GCaptainSource:
    def __init__(self, min_relevance: int = 2):
        # min_relevance=2: al menos 2 keywords para pasar al LLM
        self.min_relevance = min_relevance

    def fetch(self) -> list[GCaptainEntry]:
        feed = feedparser.parse(RSS_URL)
        results = []
        for entry in feed.entries:
            text = f"{entry.get('title','')} {entry.get('summary','')}".lower()
            score = sum(1 for kw in KEYWORDS_SHIPPING_GLOBAL if kw in text)
            if score >= self.min_relevance:
                results.append(GCaptainEntry(
                    title=entry.get("title", ""),
                    summary=entry.get("summary", ""),
                    published=datetime(*entry.published_parsed[:6]),
                    link=entry.get("link", ""),
                    relevance_score=score,
                ))
        return results  # lista vacía es data_unavailable legítimo, no error