# scripts/validate_infrastructure.py
import sys
from pathlib import Path

# Agregar raíz del proyecto al path para importar src/
sys.path.insert(0, str(Path(__file__).parent.parent))

import yaml
from src.cis.storage import init_db, SCHEMA
from src.cis.config_models import FilterMatrix, Corridor

def validate_storage():
    """Valida que storage.py funcione correctamente."""
    print("=== Validando storage.py ===")
    try:
        test_db = Path("/tmp/test_cis.db")
        init_db(test_db)
        print("✓ init_db() ejecutado sin errores")
        
        import sqlite3
        conn = sqlite3.connect(test_db)
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        conn.close()
        
        expected_tables = [
            'raw_signals', 'opportunities', 'filter_results',
            'validated_opportunities', 'data_quality_logs', 'hs_mapping_rules'
        ]
        actual_tables = [t[0] for t in tables]
        
        for table in expected_tables:
            if table in actual_tables:
                print(f"✓ Tabla {table} creada")
            else:
                print(f"✗ Tabla {table} FALTA")
                return False
        
        test_db.unlink()
        print("✓ storage.py funcional\n")
        return True
    except Exception as e:
        print(f"✗ Error en storage.py: {e}\n")
        import traceback
        traceback.print_exc()
        return False

def validate_config_models():
    """Valida que config_models.py cargue los YAMLs correctamente."""
    print("=== Validando config_models.py ===")
    try:
        with open("config/filter_matrix.yaml") as f:
            filter_data = yaml.safe_load(f)
        
        # Extraer solo la sección de filtros (FilterMatrix no incluye corridors)
        filter_matrix_data = {
            "data_quality": filter_data["data_quality"],
            "hs_classification": filter_data["hs_classification"],
            "pesos": {
                "regulatorio": filter_data["filtros"]["regulatorio"]["peso"],
                "vigencia": filter_data["filtros"]["vigencia"]["peso"],
                "logistico": filter_data["filtros"]["logistico"]["peso"],
                "financiero": filter_data["filtros"]["financiero"]["peso"]
            },
            "decay_classification": filter_data["filtros"]["vigencia"]["decay_classification"],
            "liquidez_fase_1_manual": filter_data["liquidez"]["fase_1_manual"],
            "score_minimo_ejecucion": filter_data["score_minimo_ejecucion"]
        }
        
        filter_matrix = FilterMatrix(**filter_matrix_data)
        print("✓ filter_matrix.yaml carga correctamente")
        print(f"  - score_minimo_ejecucion: {filter_matrix.score_minimo_ejecucion}")
        print(f"  - p90_buffer_factor: {filter_matrix.data_quality.p90_buffer_factor}")
        
        with open("config/corridors.yaml") as f:
            corridors_data = yaml.safe_load(f)
        
        if isinstance(corridors_data, list):
            for corr_data in corridors_data:
                corridor = Corridor(**corr_data)
                print(f"✓ Corredor {corridor.id} carga correctamente")
        else:
            corridor = Corridor(**corridors_data)
            print(f"✓ Corredor {corridor.id} carga correctamente")
        
        print("✓ config_models.py funcional\n")
        return True
    except Exception as e:
        print(f"✗ Error en config_models.py: {e}\n")
        import traceback
        traceback.print_exc()
        return False

def validate_yaml_syntax():
    """Valida sintaxis de todos los YAMLs."""
    print("=== Validando sintaxis de YAMLs ===")
    yaml_files = [
        "config/filter_matrix.yaml",
        "config/corridors.yaml",
        "config/nodes.yaml",
        "config/sectors.yaml"
    ]
    
    all_ok = True
    for yaml_file in yaml_files:
        try:
            with open(yaml_file) as f:
                yaml.safe_load(f)
            print(f"✓ {yaml_file} sintaxis OK")
        except Exception as e:
            print(f"✗ {yaml_file} error: {e}")
            all_ok = False
    
    print()
    return all_ok

if __name__ == "__main__":
    results = [
        validate_yaml_syntax(),
        validate_storage(),
        validate_config_models()
    ]
    
    if all(results):
        print("=== TODAS LAS VALIDACIONES PASARON ===")
        sys.exit(0)
    else:
        print("=== ALGUNAS VALIDACIONES FALLARON ===")
        sys.exit(1)