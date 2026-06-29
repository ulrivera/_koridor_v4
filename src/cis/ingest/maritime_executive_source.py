import feedparser
from dataclasses import dataclass
from datetime import datetime

RSS_URL = "https://maritime-executive.com/articles.rss"


# Maritime Executive cubre regulación, disrupciones, puertos
# Keywords más amplias porque es fuente generalista
KEYWORDS_REGULATION = [
    "china", "poland", "gdansk", "gdynia",
    "tariff", "sanction", "regulation", "customs",
    "port congestion", "disruption", "delay",
    "container", "shipping", "freight",
    "asia", "europe", "baltic",
    "suez", "panama", "canal",
    "capacity", "blank sailing", "rollover"
]

@dataclass
class MaritimeExecutiveEntry:
    title: str
    summary: str
    # published: datetime
    link: str
    relevance_score: int

class MaritimeExecutiveSource:
    def __init__(self, min_relevance: int = 2):
        self.min_relevance = min_relevance
    
    def fetch(self) -> list[MaritimeExecutiveEntry]:
        feed = feedparser.parse(RSS_URL)
        results = []
        for entry in feed.entries:
            text = f"{entry.get('title', '')} {entry.get('summary', '')}".lower()
            score = sum(1 for kw in KEYWORDS_REGULATION if kw in text)
            if score >= self.min_relevance:
                results.append(MaritimeExecutiveEntry(
                    title=entry.get("title", ""),
                    summary=entry.get("summary", ""),
                    # published=datetime(*entry.published_parsed[:6]),
                    link=entry.get("link", ""),
                    relevance_score=score,
                ))
        return results