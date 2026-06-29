import sqlite3
import json
from pathlib import Path
from datetime import date, timedelta

CORREDORES_NOMBRES = {
    "china_pl": "China (CHN) → Polonia (POL)",
}

def generar_ficha(opportunity_id: int, db_path: Path) -> str:
    conn = sqlite3.connect(db_path)
    row = conn.execute("""
        SELECT o.id, o.corredor, o.sector, o.fecha_evaluacion, o.mitigaciones_aplicadas,
               fr.score_total, fr.recomendacion, fr.hard_block_aplicado, fr.motivo_hard_block,
               fr.estado_regulatorio, fr.valor_regulatorio,
               fr.estado_vigencia, fr.valor_vigencia,
               fr.estado_logistico, fr.valor_logistico,
               fr.estado_financiero, fr.valor_financiero,
               fr.colchon_p90_aplicado, fr.resultado_regla_hs,
               rs.valor, rs.fuente, rs.texto_origen, rs.fecha
        FROM opportunities o
        JOIN filter_results fr ON fr.opportunity_id = o.id
        JOIN raw_signals rs ON rs.id = o.raw_signal_id
        WHERE o.id = ?
    """, (opportunity_id,)).fetchone()
    conn.close()

    if not row:
        return f"# Error: Oportunidad {opportunity_id} no encontrada"

    (opp_id, corredor, sector, fecha_eval, mitigaciones_json, score, rec, hard_block, motivo_hb,
     est_reg, val_reg, est_vig, val_vig, est_log, val_log, est_fin, val_fin,
     p90, hs_result, valor_base, fuente, texto, fecha_señal) = row

    # === Cálculos derivados ===
    precio_venta = valor_base * 1.20

    conn = sqlite3.connect(db_path)
    flete_row = conn.execute("""
        SELECT valor FROM raw_signals
        WHERE corredor = ? AND fuente LIKE 'freightos_%'
        ORDER BY fecha DESC LIMIT 1
    """, (corredor,)).fetchone()
    conn.close()
    flete = flete_row[0] if flete_row else 0.0

    costo_colchon = valor_base + p90
    margen = precio_venta - costo_colchon
    margen_pct = margen / precio_venta if precio_venta > 0 else 0.0

    # Sensibilidad: solo tipo cambio (flete es costo de contenedor, no desagregado)
    margen_fx_5 = (precio_venta * 0.95 - costo_colchon) / (precio_venta * 0.95)

    factor_p90 = p90 / valor_base if valor_base > 0 else 0.0

    try:
        fecha_sig = date.fromisoformat(fecha_señal)
        dias = (date.today() - fecha_sig).days
        fecha_exp = (fecha_sig + timedelta(days=90)).isoformat()
    except Exception:
        dias = 0
        fecha_exp = "N/A"

    if dias <= 30:
        ventana = "alta"
    elif dias <= 90:
        ventana = "media"
    else:
        ventana = "baja"

    liquidez = "No confirmada (manual en Fase 1)"

    hs_code = "N/A"
    keyword = "N/A"
    if texto and "HS " in texto:
        try:
            hs_code = texto.split("HS ")[1].split(",")[0]
            keyword = f"HS {hs_code}"
        except Exception:
            pass

    corredor_nombre = CORREDORES_NOMBRES.get(corredor, corredor)
    confianza = "ALTA" if score >= 70 else "MEDIA" if score >= 55 else "BAJA"

    try:
        mitigaciones = json.loads(mitigaciones_json) if mitigaciones_json else {}
    except Exception:
        mitigaciones = {}

    mitigaciones_txt = (
        json.dumps(mitigaciones, indent=4, ensure_ascii=False)
        if mitigaciones else "Sin detalles"
    )
    texto_crudo = (texto or "")[:500]
    if texto and len(texto) > 500:
        texto_crudo += "..."

    md = f"""# Ficha de Oportunidad {opp_id}

## Encabezado
- **Corredor:** {corredor_nombre}
- **Sector:** {sector}
- **Fecha evaluación:** {fecha_eval}
- **Score total:** {score:.1f} / 100
- **Recomendación:** `{rec}`
- **Fuente señal:** {fuente}
- **Confianza:** {confianza}

## Datos de la Señal
- **Precio unitario:** ${valor_base:.2f}
- **Flete contenedor:** ${flete:.2f}

## Desglose de Filtros

### 1. Regulatorio — {est_reg}
- **Código HS matcheado:** {hs_code}
- **Keyword detonante:** {keyword}
- **Penalización:** {val_reg:.1f}

### 2. Vigencia — {est_vig}
- **Días desde señal:** {dias}
- **Ventana:** {ventana}
- **Fecha expiración:** {fecha_exp}
- **Penalización:** {val_vig:.1f}

### 3. Logístico — {est_log}
- **Flete contenedor:** ${flete:.2f}
- **Penalización:** {val_log:.1f}
- **Nota:** Flete es costo de contenedor, no desagregado por unidad en Fase 1.

### 4. Financiero — {est_fin}
- **Costo unitario:** ${valor_base:.2f}
- **Colchón P90:** ${p90:.2f} ({factor_p90:.1%})
- **Costo con colchón:** ${costo_colchon:.2f}
- **Margen neto:** ${margen:.2f} ({margen_pct:.1%})
- **Penalización:** {val_fin:.1f}

## Sensibilidad de Margen
- **Nota:** Flete es costo de contenedor, no desagregado por unidad.
- **Si tipo cambio +5%:** margen {margen_fx_5:.1%}

## Mitigaciones Aplicadas
{mitigaciones_txt}

## Flags
- **Hard block:** {'SÍ' if hard_block else 'No'}
{f'- Motivo hard block: {motivo_hb}' if hard_block and motivo_hb else ''}
- **Liquidez:** {liquidez}

## Texto Origen (señal cruda)
{texto_crudo}

---
*Ficha generada automáticamente. Redacción final por analista.*
"""
    return md

def generar_fichas_score_alto(db_path: Path, score_min: int = 55) -> list[str]:
    conn = sqlite3.connect(db_path)
    opps = conn.execute("""
        SELECT o.id FROM opportunities o
        JOIN filter_results fr ON fr.opportunity_id = o.id
        WHERE fr.score_total >= ?
    """, (score_min,)).fetchall()
    conn.close()

    fichas = []
    for (opp_id,) in opps:
        ficha = generar_ficha(opp_id, db_path)
        fichas.append(ficha)
        output_path = Path(f"data/fichas/oportunidad_{opp_id}.md")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(ficha, encoding="utf-8")

    return fichas