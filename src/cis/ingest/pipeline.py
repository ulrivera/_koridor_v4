import json
import sqlite3
from datetime import date
from pathlib import Path
from scipy import stats
import numpy as np
from collections import defaultdict
from .sources import DataSource, RawPricePoint

class IngestionPipeline:
    def __init__(self, db_path: Path, sources: list[DataSource], rss_sources: list = None):
        self.db_path = db_path
        self.sources = sources
        self.rss_sources = rss_sources or []  # ← NUEVO: lista de fuentes RSS
    
    def run(self, corredor: str, sector: str, fecha: date, min_sources: int = 1, max_std_dev: float = 15.0):
        # ============================================
        # PARTE 1: Fuentes estructuradas (código existente)
        # ============================================
        all_points = []
        for source in self.sources:
            points = source.fetch(corredor, sector, fecha)
            all_points.extend(points)
        
        # Agrupar por tipo de dato (extraer del nombre de fuente)
        grupos = defaultdict(list)
        for point in all_points:
            partes = point.fuente.split("_", 2)
            if len(partes) >= 3:
                grupo = f"{partes[1]}_{partes[2]}"
            else:
                grupo = point.fuente
            grupos[grupo].append(point)
        
        conn = sqlite3.connect(self.db_path)
        
        for grupo, points in grupos.items():
            if len(points) < min_sources:
                estado_calidad = "data_unavailable"
                desviacion = None
            else:
                valores = [p.valor for p in points]
                mean = np.mean(valores)
                std = np.std(valores)
                desviacion = (std / mean * 100) if mean > 0 else 0
                
                if desviacion > max_std_dev:
                    estado_calidad = "low_confidence"
                else:
                    estado_calidad = "ok"
            
            for point in points:
                conn.execute("""
                    INSERT INTO raw_signals (fuente, fecha, corredor, sector, valor, estado_calidad, fuentes_usadas, desviacion_estandar, texto_origen)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    point.fuente,
                    point.fecha.isoformat(),
                    corredor,
                    sector,
                    point.valor,
                    estado_calidad,
                    json.dumps([p.fuente for p in points]),
                    desviacion,
                    point.texto_origen
                ))
            
            if estado_calidad != "ok":
                motivo = "fuente_no_disponible" if estado_calidad == "data_unavailable" else "desviacion_alta"
                conn.execute("""
                    INSERT INTO data_quality_logs (raw_signal_id, motivo, detalle, fecha)
                    VALUES (NULL, ?, ?, ?)
                """, (motivo, f"Grupo: {grupo}, Fuentes: {len(points)}, Desviación: {desviacion}", fecha.isoformat()))
        
        # ============================================
        # PARTE 2: Fuentes RSS (NUEVO - integra aquí)
        # ============================================
        for rss_source in self.rss_sources:
            try:
                entries = rss_source.fetch()
                source_name = rss_source.__class__.__name__.lower().replace('source', '')
                
                for entry in entries:
                    # RSS no tiene valor numérico directo, se marca con valor=0
                    # El texto completo va en texto_origen para procesamiento posterior con LLM
                    conn.execute("""
                        INSERT INTO raw_signals (fuente, fecha, corredor, sector, valor, estado_calidad, fuentes_usadas, desviacion_estandar, texto_origen)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        f"rss_{source_name}",
                        entry.published.date().isoformat(),
                        corredor,
                        sector,
                        0.0,  # RSS no tiene valor numérico, se procesa con LLM después
                        "ok",  # Ya pasó filtro de keywords, se marca como ok
                        json.dumps([source_name]),
                        None,  # No hay desviación para texto
                        f"{entry.title}\n\n{entry.summary}"  # Texto completo para LLM
                    ))
                
                print(f"[RSS] {source_name}: {len(entries)} entradas relevantes guardadas")
                
            except Exception as e:
                print(f"Error procesando RSS {rss_source.__class__.__name__}: {e}")
                # No tumba el pipeline, solo loguea el error
        
        conn.commit()
        conn.close()