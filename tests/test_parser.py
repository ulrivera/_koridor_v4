import feedparser

feed = feedparser.parse('https://maritime-executive.com/articles.rss')

for entry in feed.entries:
    # Verificamos si 'published_parsed' existe
    if hasattr(entry, 'published_parsed'):
        print(f"Título: {entry.title}")
        print(f"Fecha: {entry.published_parsed}")
    else:
        print(f"Título: {entry.title} (Sin fecha disponible)")