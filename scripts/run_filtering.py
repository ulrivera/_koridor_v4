from pathlib import Path
import yaml
from src.cis.decision_engine import procesar_senales_ok
from src.cis.briefing import generar_fichas_score_alto

def main():
    db_path = Path("data/cis.db")
    
    with open("config/filter_matrix.yaml") as f:
        config = yaml.safe_load(f)
    
    filter_config = {
        "decay_classification": config["filtros"]["vigencia"].get("decay_classification", {}),
        "p90_buffer_factor": config["data_quality"].get("p90_buffer_factor", 1.10),
        "score_minimo_ejecucion": config.get("score_minimo_ejecucion", 55)
    }
    
    print("Ejecutando motor de filtros...")
    evaluaciones = procesar_senales_ok(db_path, filter_config)
    
    print(f"\nSeñales evaluadas: {len(evaluaciones)}")
    
    from collections import Counter
    recs = Counter(e.recomendacion for e in evaluaciones)
    print("\nDistribución de recomendaciones:")
    for rec, count in recs.items():
        print(f"  {rec}: {count}")
    
    hard_blocks = [e for e in evaluaciones if e.hard_block_aplicado]
    print(f"\nHard blocks aplicados: {len(hard_blocks)}")
    
    print("\nGenerando fichas para score ≥ 55...")
    fichas = generar_fichas_score_alto(db_path, score_min=55)
    print(f"Fichas generadas: {len(fichas)}")

if __name__ == "__main__":
    main()