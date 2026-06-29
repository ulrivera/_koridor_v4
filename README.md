# Koridor

Es un sistema de inteligencia comercial que automatiza la evaluación preliminar de señales de mercado de comercio internacional. Convierte datos crudos de fuentes como UN Comtrade y Freightos en fichas de oportunidad con score, recomendación y filtros regulatorios/financieros.

## Propósito
Filtro de oportunidades inviables en minutos de asimetrias en el comercio internacional., priorizando las que merecen estudio profundo.

## Arquitectura

```mermaid
flowchart LR
    A[Señales crudas<br/>Comtrade, Freightos] --> B[(SQLite<br/>raw_signals)]
    B --> C[decision_engine.py<br/>Orquestador]
    C --> D[filters.py<br/>Motor de 4 filtros]
    D --> E[(filter_results)]
    E --> F[briefing.py<br/>Generador de fichas]
    F --> G[Fichas .md<br/>data/fichas/]
    
    H[config/*.yaml] -.-> C
    H -.-> D
```

## Stack
Python 3.14
SQLite (WAL mode) — persistencia ligera, sin dependencias de infraestructura
Pydantic — validación de configuración
PyYAML — configuración externa
pytest — tests unitarios
Sin frameworks web, sin ORM pesado, sin servicios externos en runtime. Diseñado para correr local y ser desplegable en cualquier entorno.

## Instalación
```git clone <repo-url>
cd koridor
python3 -m venv venv
source venv/bin/activate
pip install -e .```

Dependencias principales (definidas en pyproject.toml):
    - pydantic>=2.0
    - pyyaml>=6.0
    - pytest>=8.0

## Uso

1. Validar infraestructura
``` 
python
python3 scripts/validate_infrastructure.py
```

2. Poblar base de datos con datos de prueba
```
python3 scripts/seed_db.py
```

3. Ejecutar motor de decisión

```
python3 -c "
from pathlib import Path
import yaml
from src.cis.decision_engine import procesar_senales_ok

with open('config/filter_matrix.yaml') as f:
    config = yaml.safe_load(f)

evaluaciones = procesar_senales_ok(Path('data/cis.db'), config)
for ev in evaluaciones:
    print(f'Opp {ev.opportunity_id}: score {ev.score_total:.1f}, rec {ev.recomendacion}')
"
```


4. Generar fichas de oportunidades

```
python3 -c "
from pathlib import Path
from src.cis.briefing import generar_fichas_score_alto

fichas = generar_fichas_score_alto(Path('data/cis.db'), score_min=55)
print(f'{len(fichas)} fichas generadas en data/fichas/')
"
```

5. Correr tests
```
pytest tests/ -v
```

15 tests cubriendo: match/sin-match HS, vigencia fresca/media/expirada, flete informativo, margen negativo/bajo/saludable, cálculo de score, recomendaciones.


## Makefile
Comandos disponibles:

```
seed:
	python3 scripts/seed_db.py

test:
	pytest tests/ -v

validate:
	python3 scripts/validate_infrastructure.py

fichas:
	python3 -c "from pathlib import Path; from src.cis.briefing import generar_fichas_score_alto; generar_fichas_score_alto(Path('data/cis.db'), score_min=55)"

run:
	python3 -c "from pathlib import Path; import yaml; from src.cis.decision_engine import procesar_senales_ok; config = yaml.safe_load(open('config/filter_matrix.yaml')); procesar_senales_ok(Path('data/cis.db'), config)"
```


## Ejemplo de output
Ficha generada para oportunidad con score 100:

```
# Ficha de Oportunidad 133

## Encabezado
- Corredor: China (CHN) → Polonia (POL)
- Sector: componentes_electronicos
- Score total: 100.0 / 100
- Recomendación: `execute`
- Confianza: ALTA

## Datos de la Señal
- Precio unitario: $100.00
- Flete contenedor: $8418.61

## Desglose de Filtros
1. Regulatorio — pass (HS 8471 matcheado)
2. Vigencia — pass (0 días, ventana alta)
3. Logístico — pass (flete informativo, no desagregado)
4. Financiero — pass (margen 8.3% tras colchón P90)

## Sensibilidad
- Si tipo cambio +5%: margen 3.5%

## Flags
- Hard block: No
- Liquidez: No confirmada (manual en Fase 1)
```

Ver ejemplo completo en docs/examples/oportunidad_133.md.
Decisiones de diseño clave
Flete como dato informativo (Fase 1)
El flete se ingiere como costo de contenedor completo, no desagregado por unidad. Razón: sin Qty confiable en la señal, cualquier distribución es estimación que degrada el ratio de acierto. El filtro logístico no bloquea; solo reporta el valor para referencia del analista.
Colchón P90 sobre volatilidad histórica
El margen no se calcula sobre precio esperado, sino sobre precio - (costo + P90). Esto fuerza al sistema a descartar oportunidades que solo son rentables en escenario base, no en escenario realista con volatilidad.
Umbrales externalizados en YAML
Todos los parámetros de negocio (score mínimo, días de vigencia, pesos de filtros) viven en config/filter_matrix.yaml. Ajustar el motor no requiere tocar código.
Score = 100 - suma de penalizaciones
No es un promedio ponderado. Cada filtro resta puntos directamente. Un hard_block resta 100 (descarte automático). Esto hace el scoring interpretable: el analista ve exactamente qué penalizó.
Limitaciones conocidas de Fase 1
Flete no desagregado: no se puede calcular margen landed real sin Qty confiable
Liquidez manual: no hay integración con COMTRADE para validar volumen de comercio
Sin backtesting: los umbrales (5% margen mínimo, 55 score mínimo) son arbitrarios, no calibrados contra resultados reales
Parser de señales frágil: el texto origen HS 8471, FOB 1000, Qty 10 se parsea sin trazabilidad de cómo se deriva cada campo
Un solo corredor: china_pl es el único configurado; el sistema no valida multi-corredor
Sin UI: output es markdown, no hay dashboard ni comparador visual
Estas limitaciones son conscientes. Fase 1 prioriza extremo-a-extremo funcional sobre completitud.


## Roadmap Fase 2

Priorizado por impacto comercial:
Parser robusto con trazabilidad: módulo parsers/ que loguea cómo se deriva cada campo desde el texto origen
Liquidez automatizada: integración con UN Comtrade API para validar volumen de comercio por corredor
Backtesting: tomar 50 oportunidades históricas, comparar recomendación vs resultado real, calibrar umbrales
Flete desagregado: cuando Qty sea confiable, reactivar filtro logístico con hard_block real (>30%)
Multi-corredor: soportar N corredores con configs específicas (aranceles, tiempos tránsito, riesgos cambiarios)
Dashboard web: reemplazar fichas markdown con interfaz de filtrado y comparación

## Estructura del proyecto

```
koridor/
├── .gitignore
├── pyproject.toml
├── Makefile
├── README.md
├── config/
│   ├── nodes.yaml          # Definición de nodos (CHN, POL, etc.)
│   ├── sectors.yaml        # Sectores económicos
│   ├── corridors.yaml      # Corredores configurados
│   └── filter_matrix.yaml  # Umbrales y pesos del motor
├── src/
│   └── cis/
│       ├── __init__.py
│       ├── config_models.py    # Modelos Pydantic de configuración
│       ├── storage.py          # Schema SQLite y init_db()
│       ├── filters.py          # Motor de 4 filtros
│       ├── decision_engine.py  # Orquestador
│       └── briefing.py         # Generador de fichas
├── scripts/
│   ├── seed_db.py              # Datos de prueba reproducibles
│   └── validate_infrastructure.py
├── tests/
│   └── test_decision_engine.py # 15 tests del motor
├── docs/
│   ├── architecture.md         # Decisiones de diseño detalladas
│   ├── business_logic.md       # Explicación de filtros y scoring
│   └── examples/
│       └── oportunidad_133.md  # Ficha real como caso de estudio
└── data/                       # Ignorada en git
    ├── cis.db                  # Base de datos SQLite
    └── fichas/                 # Fichas generadas
```

## Estado actual

- MVP funcional: extremo a extremo operativo con datos de prueba
- 15/15 tests pasando
- Infraestructura validada: storage, config_models, YAMLs, corredor piloto
- Fase 1 completa: triaje automático con 4 filtros, fichas markdown, scoring interpretable

Próximo hito: parser robusto + backtesting para calibrar umbrales con datos reales.

## Licencia

Pendiente de definición.

## Contacto

Pendiente de definición.# _koridor_v4
# _koridor_v4
