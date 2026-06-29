import yfinance as yf
from datetime import date, timedelta
from .sources import DataSource, RawPricePoint

class YFinanceSource(DataSource):
    def __init__(self, ticker_categories: dict[str, list[str]]):
        # ticker_categories: {
        #   "commodities": ["HG=F", "SI=F"],
        #   "shipping_proxy": ["ZIM", "SBLK"]
        # }
        self.ticker_categories = ticker_categories

    def fetch(self, corredor: str, sector: str, fecha: date) -> list[RawPricePoint]:
        results = []

        for category, tickers in self.ticker_categories.items():
            for ticker in tickers:
                try:
                    # Usar rango de 5 días para cubrir fines de semana/festivos
                    data = yf.download(
                        ticker,
                        start=fecha - timedelta(days=5),
                        end=fecha + timedelta(days=1),
                        progress=False
                    )
                    if data.empty:
                        continue

                    # Acceder al valor más reciente vía tupla de columna (MultiIndex)
                    close_series = data[("Close", ticker)]
                    if close_series.empty:
                        continue

                    ultimo_valor = close_series.iloc[-1]
                    ultimo_fecha = close_series.index[-1]

                    results.append(RawPricePoint(
                        fuente=f"yfinance_{category}_{ticker}",
                        fecha=ultimo_fecha.date() if hasattr(ultimo_fecha, 'date') else fecha,
                        corredor=corredor,
                        sector=sector,
                        valor=float(ultimo_valor)
                    ))
                except Exception:
                    continue

        return results