import feedparser
from dataclasses import dataclass
from datetime import datetime

RSS_URL = "https://splash247.com/feed/"

# Splash247 enfocado en Asia shipping, muy relevante para corredor CHN→EU
KEYWORDS_SHIPPING_ASIA = [
    # Enfocado en Asia pero más inclusivo
    "china", "shanghai", "ningbo", "shenzhen", "qingdao", "tianjin",
    "asia", "far east", "southeast asia", "vietnam", "thailand", "malaysia",
    "europe", "baltic", "poland", "gdansk", "rotterdam", "hamburg",
    
    # Disrupciones
    "congestion", "delay", "disruption", "diversion", "blank sailing",
    "capacity", "rate increase", "rate hike", "grI", "surcharge",
    
    # Regulación
    "tariff", "sanction", "regulation", "customs", "trade",
    
    # Costos
    "freight rate", "container rate", "fcl", "lcl", "spot rate",
    
    # Navieras
    "cma cgm", "msc", "cosco", "evergreen", "yang ming", "one", "zim",
    
    # Canales
    "suez", "red sea", "panama canal", "malacca"
]

@dataclass
class Splash247Entry:
    title: str
    summary: str
    published: datetime
    link: str
    relevance_score: int

class Splash247Source:
    def __init__(self, min_relevance: int = 2):
        self.min_relevance = min_relevance
    
    def fetch(self) -> list[Splash247Entry]:
        feed = feedparser.parse(RSS_URL)
        results = []
        for entry in feed.entries:
            text = f"{entry.get('title', '')} {entry.get('summary', '')}".lower()
            score = sum(1 for kw in KEYWORDS_SHIPPING_ASIA if kw in text)
            if score >= self.min_relevance:
                results.append(Splash247Entry(
                    title=entry.get("title", ""),
                    summary=entry.get("summary", ""),
                    published=datetime(*entry.published_parsed[:6]),
                    link=entry.get("link", ""),
                    relevance_score=score,
                ))
        return results