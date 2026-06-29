# Inventario de fuentes — Fase 1
Corredor piloto: China (CHN) → Polonia (POL)
Sector piloto: componentes electrónicos (HS 8471, 8473)
Fecha de validación: 2026-06-18

## Fuente estructurada 1 — UN Comtrade
- URL: https://comtradeapi.un.org/data/v1/get
    - preview-v1 (La versión de "Prueba Rápida" o Sandbox)
    - comtrade-v1 (La API "Principal" o de Producción)
    - comtrade-tools-v1 (La API de codigos para la segunda opcion)
- API: sí, con registro gratuito (tier free) dos claves.
- Rate limit: 100 requests/hora (verificar en cuenta)
- Cobertura HS 8471/8473 bilateral CHN→POL: verificar con query manual hoy
- Formato: JSON
- Estado: [ ] verificada hoy / [x] pendiente / [ ] inviable

## Fuente estructurada 2 — yfinance (Yahoo Finance)
- URL: https://finance.yahoo.com (vía librería `yfinance`)
- API: no requiere registro
- Ticker candidato: verificar si existe ticker relevante para commodities del sector (ej. cobre, silicio, estaño)
- Estado: [ ] verificada hoy / [x] pendiente / [ ] inviable

## Fuente proxy 2 (respaldo) — yfinance (navieras)
- Tickers validados: ZIM (24.36), SBLK (25.81)
- GOGL: no devuelve datos (inviable)
- Proxy indirecto de demanda de capacidad de flete
- Estado: [x] verificada hoy (parcial, solo ZIM y SBLK)

## Fuentes descartadas
- Shanghai Shipping Exchange (SCFI): requiere login, modelo de pago no claro
- Drewry WCI: no tiene RSS público de valores semanales, solo comunicados sobre estudios (Aunque tienen canal en youtube)
- Stooq: bloqueo JS, no automatizable sin scraping
- Trading Economics: tier gratuito insuficiente para Fase 1


## Decisiones

- Fuentes confirmadas para Sprint 1: [listar]
- Fuentes confirmadas para Sprint 1: UN Comtrade + yfinance (commodities) + SSE (SCFI)
- Respaldo si SSE falla: yfinance con tickers ZIM, SBLK
- Fuentes confirmadas para Sprint 1: [listar]
    - Estructurada 1
        - Comtrade
        - Yfinance
    - Proxy 1: Viables para RSS
        - gCaptain, (Sxript Probado)
        - Xeneta API (La más recomendada): benchmarking de tarifas de fletes oceánicos y aéreos
        - Freightos Rate API (WebCargo): Su API permite buscar tarifas de fletes internacionales y aéreos de múltiples freight 
        - Baltic Exchange (vía APIs de datos financieros o marítimos) índices de carga a granel (dry bulk) o tanqueros, el Baltic 
        - Searates API (by DP World) plataformas logísticas más completas. Rastreo de contenedores por BL o número de contenedor, 
        - MarineTraffic API
        - Spire Maritime 
        - project44
        - FourKites
        - TradeWinds, 
        - The Maritime Executive 
        - Splash247
- Si hay <3 fuentes viables, reformular: [corredor alternativo / sector alternativo]


## Limitaciones de triangulación Fase 1
- Comtrade devuelve flujos comerciales agregados por HS (precio unitario anual promedio)
- yfinance devuelve precios spot diarios de commodities y acciones
- No son directamente comparables: Comtrade 8471/8473 son productos manufacturados, yfinance HG=F es cobre (materia prima)
- Triangulación real requiere fuentes con mismo tipo de dato (ej: cobre en Comtrade vs cobre en yfinance)
- Para Fase 1, se acepta `min_sources=1`: cada señal se marca `ok` sin comparación
- Triangulación real se implementa en Fase 2 cuando haya fuentes comparables

## Fuentes RSS descartadas
- Maritime Executive: no tiene RSS público funcional, requiere parsing HTML (fuera de alcance Fase 1)
- Drewry WCI: no tiene RSS público de valores semanales
- Shanghai Shipping Exchange (SCFI): requiere login, modelo de pago no claro
- Stooq: bloqueo JS, no automatizable sin scraping
- Trading Economics: tier gratuito insuficiente

## Fuentes RSS confirmadas
- gCaptain: RSS público, 1+ entradas relevantes por ciclo
- Splash247: RSS público, enfocado en Asia shipping, 1+ entradas relevantes por ciclo