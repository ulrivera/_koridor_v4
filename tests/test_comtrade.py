from comtradeapicall import getFinalData
import pandas as pd

API_KEY = ''

df_comp_elect = getFinalData(
    subscription_key=API_KEY,
    typeCode='C',
    freqCode='A',
    clCode='HS',
    period='2023',
    reporterCode='156',
    cmdCode='8471,8473',
    flowCode='X',
    partnerCode='616',
    partner2Code='0',
    customsCode='C00',
    motCode='0'
)

#  VALIDACIÓN IMPORTANTE
if df_comp_elect is None:
    print(" La API no devolvió datos. Posibles causas:")
    print("   - No hay comercio entre China y Polonia para esos códigos en 2023")
    print("   - Tu API Key es inválida o expiró")
    print("   - Los códigos HS no existen")
elif len(df_comp_elect) == 0:
    print(" La consulta fue exitosa pero no encontró registros.")
else:
    print(f" Se encontraron {len(df_comp_elect)} registros")
    df_comp_elect.to_json("comex_comp_elect.json", orient="records", indent=2, force_ascii=False)
    print(" Datos guardados en comex_comp_elect.csv")
    print(df_comp_elect.info())

# para ver en terminal 
# python3 -c "import pandas as pd; df = pd.read_csv('comex_muebles.csv'); pd.set_option('display.max_columns', None); print(df.head(10))"
# python3 -c "import pandas as pd; df = pd.read_csv('comex_muebles.csv'); print(f'Filas: {len(df)}'); print(f'Columnas: {len(df.columns)}'); print(f'Nombres: {list(df.columns)}')"
# python3 -c "import pandas as pd; df = pd.read_csv('comex_muebles.csv'); print(df.describe())"