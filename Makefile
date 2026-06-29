# Makefile
.PHONY: seed test validate fichas run clean help

help:
	@echo "Comandos disponibles:"
	@echo "  make seed      - Poblar DB con datos de prueba"
	@echo "  make test      - Correr tests unitarios"
	@echo "  make validate  - Validar infraestructura"
	@echo "  make fichas    - Generar fichas de oportunidades"
	@echo "  make run       - Ejecutar motor de decisión"
	@echo "  make clean     - Limpiar DB y fichas generadas"

seed:
	python3 scripts/seed_db.py

test:
	pytest tests/ -v

validate:
	python3 scripts/validate_infrastructure.py

fichas:
	python3 -c "from pathlib import Path; from src.cis.briefing import generar_fichas_score_alto; generar_fichas_score_alto(Path('data/cis.db'), score_min=55)"

run:
	python3 -c "from pathlib import Path; import yaml; from src.cis.decision_engine import procesar_senales_ok; config = yaml.safe_load(open('config/filter_matrix.yaml')); evaluaciones = procesar_senales_ok(Path('data/cis.db'), config); print(f'{len(evaluaciones)} oportunidades evaluadas'); [print(f'  Opp {ev.opportunity_id}: score {ev.score_total:.1f}, rec {ev.recomendacion}') for ev in evaluaciones]"

clean:
	rm -f data/cis.db
	rm -rf data/fichas/
	@echo "DB y fichas eliminadas"