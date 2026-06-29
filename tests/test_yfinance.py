import yfinance as yf
import warnings
from datetime import date
import json

def fetch_prices(tickers: list[str]) -> list[dict]:
    results = []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for ticker in tickers:
            try:
                data = yf.download(ticker, period="5d", progress=False)
                if data.empty:
                    results.append({
                        "ticker": ticker,
                        "fecha": date.today().isoformat(),
                        "valor": None,
                        "estado": "data_unavailable"
                    })
                else:
                    results.append({
                        "ticker": ticker,
                        "fecha": date.today().isoformat(),
                        "valor": float(data[('Close', ticker)].iloc[-1]),
                        "estado": "ok",
                        "fuentes_usadas": json.dumps(["yfinance"])
                    })
            except Exception:
                results.append({
                    "ticker": ticker,
                    "fecha": date.today().isoformat(),
                    "valor": None,
                    "estado": "data_unavailable"
                })
    return results


# Uso correcto (después de definir la función)
tickers = ['ZIM', 'SBLK', 'GOGL']  # SN=F removido
results = fetch_prices(tickers)

# Ver resultado
for r in results:
    print(f"{r['ticker']}: {r['valor']} ({r['estado']})")

# HG=F — cobre
# GC=F — oro
# Inválidos:
# SN=F 