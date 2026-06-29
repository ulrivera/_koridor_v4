import feedparser
import requests
import json # Útil si luego quieres guardar los datos en un archivo JSON

def encontrar_y_leer_rss(url_base):
    """Busca el feed RSS en las rutas más comunes de una URL base."""
    url_base = url_base.rstrip('/')
    rutas_comunes = [
        "/feed/", "/feed", "/rss/", "/rss", "/rss.xml", 
        "/atom.xml", "/feed/rss/", "/feeds/posts/default"
    ]
    
    # User-Agent para simular un navegador real y evitar bloqueos básicos
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36'
    }
    
    for ruta in rutas_comunes:
        url_prueba = f"{url_base}{ruta}"
        try:
            response = requests.get(url_prueba, headers=headers, timeout=5)
            
            # Verificamos que la respuesta sea exitosa y parezca un XML/RSS
            if response.status_code == 200 and ('<rss' in response.text or '<feed' in response.text or '<channel' in response.text):
                feed = feedparser.parse(url_prueba)
                
                # Aseguramos que el feed tenga entradas (artículos)
                if len(feed.entries) > 0:
                    return feed, url_prueba # Retornamos el feed y la URL exacta donde lo encontramos
                    
        except requests.exceptions.RequestException:
            continue # Si hay error de conexión o timeout, probamos la siguiente ruta
            
    return None, None

def procesar_multiples_fuentes(lista_urls):
    """Itera sobre una lista de URLs, busca sus RSS y extrae las noticias."""
    resultados_finales = {}
    
    for url in lista_urls:
        print(f"\n🔍 Analizando: {url} ...")
        feed, url_rss_encontrada = encontrar_y_leer_rss(url)
        
        if feed:
            print(f"   ✅ ¡Éxito! RSS encontrado en: {url_rss_encontrada}")
            
            # Extraemos los datos de las primeras 3 noticias para nuestro diccionario
            noticias = []
            for entrada in feed.entries[:3]:
                noticias.append({
                    "titulo": entrada.get("title", "Sin título"),
                    "enlace": entrada.get("link", ""),
                    "fecha": entrada.get("published", "Fecha no disponible")
                })
                
            # Guardamos la estructura de datos lista para tu API/Base de Datos
            resultados_finales[url] = {
                "estado": "exitoso",
                "fuente": feed.feed.get("title", url),
                "url_rss": url_rss_encontrada,
                "total_articulos_disponibles": len(feed.entries),
                "noticias_recientes": noticias
            }
        else:
            print(f"   ❌ No se encontró un feed RSS válido.")
            resultados_finales[url] = {
                "estado": "fallido",
                "motivo": "No se encontró RSS en las rutas comunes"
            }
            
    return resultados_finales

# ==========================================
# 🚀 EJECUCIÓN DEL SCRIPT
# ==========================================

# 1. Defines tu lista de webs (puedes agregar todas las que quieras)
urls_maritimas = [
    "https://gcaptain.com",
    "https://splash247.com",
    "https://maritime-executive.com",
    "https://safety4sea.com",
    "https://www.drewry.co.uk" # La ponemos para comprobar que falla elegantemente
]

# 2. Ejecutamos la función
datos_para_api = procesar_multiples_fuentes(urls_maritimas)

# 3. Imprimimos un resumen final
print("\n" + "="*50)
print("📊 RESUMEN DE DATOS PARA TU API")
print("="*50)

for url, data in datos_para_api.items():
    if data["estado"] == "exitoso":
        print(f"\n🔹 {data['fuente']} ({data['total_articulos_disponibles']} artículos totales)")
        print(f"   URL RSS: {data['url_rss']}")
        print(f"   Última noticia: {data['noticias_recientes'][0]['titulo']}")

# 💡 TIP: Si quieres guardar todo esto en un archivo JSON para usarlo después:
# with open("noticias_maritimas.json", "w", encoding="utf-8") as f:
#     json.dump(datos_para_api, f, ensure_ascii=False, indent=4)