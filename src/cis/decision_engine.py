# src/cis/decision_engine.py
import sqlite3
import json
from datetime import date
from pathlib import Path
from .filters import FilterEngine

def procesar_senales_ok(db_path: Path, filter_config: dict) -> list:
    conn = sqlite3.connect(db_path)
    
    senales = conn.execute("""
        SELECT rs.id, rs.corredor, rs.sector, rs.fecha, rs.valor, rs.texto_origen,
               (SELECT fr.valor FROM raw_signals fr 
                WHERE fr.corredor = rs.corredor 
                AND fr.fuente LIKE 'freightos_%'
                ORDER BY fr.fecha DESC LIMIT 1) as flete_valor
        FROM raw_signals rs
        WHERE rs.estado_calidad = 'ok'
        AND rs.valor > 0
    """).fetchall()

    
    engine = FilterEngine(db_path, filter_config)
    evaluaciones = []
    
    for row in senales:
        signal_id, corredor, sector, fecha_str, valor_base, texto, flete = row
        
        # Insertar oportunidad usando la misma conexión
        cursor = conn.execute("""
            INSERT INTO opportunities (raw_signal_id, corredor, sector, fecha_evaluacion, mitigaciones_aplicadas, estado)
            VALUES (?, ?, ?, ?, ?, 'evaluada')
        """, (signal_id, corredor, sector, fecha_str, "{}"))
        opportunity_id = cursor.lastrowid
        
        signal_data = {
            "sector": sector,
            "descripcion_producto": texto or "",
            "fecha_señal": date.fromisoformat(fecha_str),
            "fecha_hoy": date.today(),  # ← NUEVO: usar hoy para vigencia
            "costo_unitario": valor_base,
            "flete_contenedor": flete or 0,
            "precio_venta_estimado": valor_base * 1.20,
            "volatilidad_historica": valor_base * 0.10,
            "liquidez_confirmada": None
        }
        
        evaluation = engine.evaluate(opportunity_id, signal_data)
        engine.persist_evaluation(evaluation, conn)  # pasar conexión reutilizable
        evaluaciones.append(evaluation)
    
    conn.commit()
    conn.close()
    
    return evaluaciones