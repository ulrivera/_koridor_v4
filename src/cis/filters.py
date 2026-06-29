import sqlite3
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Literal

FilterState = Literal["pass", "penalty", "hard_block"]

@dataclass
class FilterResult:
    estado: FilterState
    valor: float
    motivo: str

@dataclass
class OpportunityEvaluation:
    opportunity_id: int
    estado_regulatorio: FilterState
    valor_regulatorio: float
    motivo_regulatorio: str
    estado_vigencia: FilterState
    valor_vigencia: float
    motivo_vigencia: str
    estado_logistico: FilterState
    valor_logistico: float
    motivo_logistico: str
    estado_financiero: FilterState
    valor_financiero: float
    motivo_financiero: str
    score_total: float
    colchon_p90_aplicado: float
    resultado_regla_hs: Literal["match_encontrado", "sin_match"]
    resultado_chequeo_liquidez: Literal["confirmado", "no_confirmado", "no_aplica"]
    recomendacion: Literal["execute", "sell_analysis", "monitor", "discard", "manual_review_required"]
    hard_block_aplicado: bool
    motivo_hard_block: str | None

class FilterEngine:
    def __init__(self, db_path: Path, filter_config: dict):
        self.db_path = db_path
        self.config = filter_config

    def evaluate(self, opportunity_id: int, signal_data: dict) -> OpportunityEvaluation:
        """
        signal_data debe contener:
        - sector: str
        - descripcion_producto: str
        - fecha_señal: date
        - costo_unitario: float (precio por unidad, NO incluye flete)
        - flete_contenedor: float (costo fijo, informativo, no se suma al costo unitario)
        - precio_venta_estimado: float
        - volatilidad_historica: float (para P90)
        - liquidez_confirmada: bool | None
        """
        # Filtro logístico: solo informativo en Fase 1 (flete de contenedor, no desagregado)
        flete = signal_data.get("flete_contenedor", 0)
        costo_unitario = signal_data.get("costo_unitario", 0)
        filtro_log = FilterResult(
            "pass", 0.0,
            f"Flete contenedor: ${flete:.2f} (informativo, no desagregado por unidad)"
        )

        # Filtro regulatorio (HS)
        resultado_hs = self._check_hs_mapping(signal_data["sector"], signal_data["descripcion_producto"])
        if resultado_hs == "sin_match":
            filtro_reg = FilterResult("hard_block", 100.0, "Sin match en motor de reglas HS")
        else:
            filtro_reg = FilterResult("pass", 0.0, "Match HS encontrado")

        # Filtro de vigencia
        filtro_vig = self._check_vigencia(
            signal_data["fecha_señal"],
            date.today()
        )

        # Filtro financiero: usa costo_unitario, NO suma flete_contenedor
        filtro_fin = self._check_financiero(
            signal_data["costo_unitario"],
            signal_data["precio_venta_estimado"],
            signal_data["volatilidad_historica"]
        )

        # Calcular score_total
        score_total = 100.0 - (
            filtro_reg.valor +
            filtro_vig.valor +
            filtro_log.valor +
            filtro_fin.valor
        )

        # Determinar hard_block
        hard_block = any(f.estado == "hard_block" for f in [filtro_reg, filtro_vig, filtro_log, filtro_fin])
        motivo_hard_block = None
        if hard_block:
            motivos = [f.motivo for f in [filtro_reg, filtro_vig, filtro_log, filtro_fin] if f.estado == "hard_block"]
            motivo_hard_block = "; ".join(motivos)

        # Determinar recomendación
        recomendacion = self._determine_recommendation(
            score_total, hard_block, resultado_hs, signal_data.get("liquidez_confirmada")
        )

        # Liquidez (manual en Fase 1)
        if signal_data.get("liquidez_confirmada") is None:
            resultado_liquidez = "no_aplica"
        elif signal_data["liquidez_confirmada"]:
            resultado_liquidez = "confirmado"
        else:
            resultado_liquidez = "no_confirmado"

        # Colchón P90 aplicado
        colchon_p90 = signal_data["volatilidad_historica"] * self.config.get("p90_buffer_factor", 1.0)

        return OpportunityEvaluation(
            opportunity_id=opportunity_id,
            estado_regulatorio=filtro_reg.estado,
            valor_regulatorio=filtro_reg.valor,
            motivo_regulatorio=filtro_reg.motivo,
            estado_vigencia=filtro_vig.estado,
            valor_vigencia=filtro_vig.valor,
            motivo_vigencia=filtro_vig.motivo,
            estado_logistico=filtro_log.estado,
            valor_logistico=filtro_log.valor,
            motivo_logistico=filtro_log.motivo,
            estado_financiero=filtro_fin.estado,
            valor_financiero=filtro_fin.valor,
            motivo_financiero=filtro_fin.motivo,
            score_total=score_total,
            colchon_p90_aplicado=colchon_p90,
            resultado_regla_hs=resultado_hs,
            resultado_chequeo_liquidez=resultado_liquidez,
            recomendacion=recomendacion,
            hard_block_aplicado=hard_block,
            motivo_hard_block=motivo_hard_block
        )

    def _check_hs_mapping(self, sector: str, descripcion: str) -> Literal["match_encontrado", "sin_match"]:
        conn = sqlite3.connect(self.db_path)
        row = conn.execute("""
            SELECT codigo_hs FROM hs_mapping_rules
            WHERE sector = ? AND (
                palabra_clave_o_patron = ? OR
                ? LIKE '%' || palabra_clave_o_patron || '%'
            )
            AND (vigencia_hasta IS NULL OR vigencia_hasta >= date('now'))
            LIMIT 1
        """, (sector, descripcion, descripcion)).fetchone()
        conn.close()
        return "match_encontrado" if row else "sin_match"

    def _check_vigencia(self, fecha_señal: date, fecha_hoy: date) -> FilterResult:
        dias_transcurridos = (fecha_hoy - fecha_señal).days
        decay = self.config.get("decay_classification", {})

        high_max = decay.get("high_max_days", 30)
        medium_max = decay.get("medium_max_days", 90)

        if dias_transcurridos <= high_max:
            return FilterResult("pass", 0.0, f"Señal fresca ({dias_transcurridos} días)")
        elif dias_transcurridos <= medium_max:
            return FilterResult("penalty", 15.0, f"Señal media ({dias_transcurridos} días)")
        else:
            return FilterResult("hard_block", 100.0, f"Señal expirada ({dias_transcurridos} días)")

    def _check_financiero(self, costo_unitario: float, precio_venta: float, volatilidad: float) -> FilterResult:
        """
        Calcula margen sobre costo_unitario + colchón P90.
        El flete del contenedor NO se suma: son unidades incomparables.
        """
        colchon_p90 = volatilidad * self.config.get("p90_buffer_factor", 1.0)
        costo_con_colchon = costo_unitario + colchon_p90
        margen = precio_venta - costo_con_colchon

        if margen <= 0:
            return FilterResult("hard_block", 100.0, f"Margen negativo tras colchón P90 ({margen:.2f})")
        elif margen < (precio_venta * 0.05):
            return FilterResult("penalty", 25.0, f"Margen bajo tras colchón P90 ({margen:.2f})")
        else:
            return FilterResult("pass", 0.0, f"Margen saludable tras colchón P90 ({margen:.2f})")

    def _determine_recommendation(
        self, score_total: float, hard_block: bool, resultado_hs: str, liquidez: bool | None
    ) -> str:
        if hard_block:
            if resultado_hs == "sin_match":
                return "manual_review_required"
            return "discard"

        if liquidez is False:
            return "monitor"

        # Umbrales externalizados al config
        score_min = self.config.get("score_minimo_ejecucion", 55.0)
        score_sell = self.config.get("score_sell_analysis", 40.0)
        if score_total >= score_min:
            return "execute"
        elif score_total >= score_sell:
            return "sell_analysis"
        else:
            return "discard"

    def persist_evaluation(self, evaluation: OpportunityEvaluation, conn: sqlite3.Connection = None):
        """Si se pasa conn, la reutiliza; si no, abre nueva conexión."""
        close_conn = False
        if conn is None:
            conn = sqlite3.connect(self.db_path)
            close_conn = True

        conn.execute("""
            INSERT INTO filter_results (
                opportunity_id, estado_regulatorio, valor_regulatorio,
                estado_vigencia, valor_vigencia,
                estado_logistico, valor_logistico,
                estado_financiero, valor_financiero,
                score_total, colchon_p90_aplicado,
                resultado_regla_hs, resultado_chequeo_liquidez,
                recomendacion, hard_block_aplicado, motivo_hard_block
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            evaluation.opportunity_id,
            evaluation.estado_regulatorio, evaluation.valor_regulatorio,
            evaluation.estado_vigencia, evaluation.valor_vigencia,
            evaluation.estado_logistico, evaluation.valor_logistico,
            evaluation.estado_financiero, evaluation.valor_financiero,
            evaluation.score_total, evaluation.colchon_p90_aplicado,
            evaluation.resultado_regla_hs, evaluation.resultado_chequeo_liquidez,
            evaluation.recomendacion, int(evaluation.hard_block_aplicado), evaluation.motivo_hard_block
        ))

        if close_conn:
            conn.commit()
            conn.close()