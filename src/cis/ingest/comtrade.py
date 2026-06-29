from datetime import date
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from comtradeapicall import getFinalData
from src.cis.config import settings
from src.cis.ingest.sources import DataSource, RawPricePoint

class ComtradeSource(DataSource):
    def __init__(self, api_key: str = None):
        self.api_key = api_key or settings.comtrade_api_key
    
    def fetch(self, corredor: str, sector: str, fecha: date) -> list[RawPricePoint]:
        country_map = {
            "china_pl": {"reporter": "156", "partner": "616"}
        }
        
        sector_hs_map = {
            "componentes_electronicos": "8471,8473"
        }
        
        countries = country_map.get(corredor)
        if not countries:
            return []
        
        hs_codes = sector_hs_map.get(sector)
        if not hs_codes:
            return []
        
        try:
            year = str(fecha.year)
            
            df = getFinalData(
                subscription_key=self.api_key,
                typeCode='C',
                freqCode='A',
                clCode='HS',
                period=year,
                reporterCode=countries["reporter"],
                cmdCode=hs_codes,
                flowCode='X',
                partnerCode=countries["partner"],
                partner2Code='0',
                customsCode='C00',
                motCode='0'
            )
            
            if df is None or df.empty:
                return []
            
            results = []
            for _, row in df.iterrows():
                qty = row.get('qty', 0)
                net_wgt = row.get('netWgt', 0)
                fob_value = row.get('fobvalue', 0)
                
                if qty and qty > 0:
                    unit_price = fob_value / qty
                elif net_wgt and net_wgt > 0:
                    unit_price = fob_value / net_wgt
                else:
                    continue
                
                results.append(RawPricePoint(
                    fuente=f"comtrade_{row['cmdCode']}",
                    fecha=fecha,
                    corredor=corredor,
                    sector=sector,
                    valor=unit_price,
                    texto_origen=f"HS {row['cmdCode']}, FOB {fob_value}, Qty {qty}, NetWgt {net_wgt}"
                ))
            
            return results
            
        except Exception as e:
            print(f"Error en ComtradeSource: {e}")
            return []