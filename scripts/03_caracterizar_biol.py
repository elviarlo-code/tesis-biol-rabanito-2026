"""Genera las tablas y figuras descriptivas de residuos y bioles."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from scripts.comun import ESQUEMAS, escribir_csv

COLORES = ("#24746C", "#C18236", "#48638D")


def dibujar(quimica, ruta):
    etiquetas = [fila["tipo_biol"].capitalize() for fila in quimica]
    x = np.arange(len(etiquetas))
    for nombre, titulo, unidades, series in (
        ("nutrientes_n_p2o5_k2o", "Nutrientes reportados por lote", "Contenido reportado (%)",
         (("N", "n_pct"), ("P₂O₅", "p2o5_pct"), ("K₂O", "k2o_pct"))),
        ("ph_biol", "pH por lote", "pH", (("pH", "ph"),)),
        ("ce_reportada_biol", "CE por lote, reportada como Cec", "Cec (milimhos/cm)",
         (("Cec", "ce_reportada"),)),
    ):
        figura, ax = plt.subplots(figsize=(7, 4), layout="constrained")
        ancho = 0.23 if len(series) > 1 else 0.48
        for i, (leyenda, campo) in enumerate(series):
            valores = [float(fila[campo]) for fila in quimica]
            barras = ax.bar(
                x + (i - (len(series) - 1) / 2) * ancho, valores, ancho,
                color=COLORES[i] if len(series) > 1 else COLORES[:len(x)], label=leyenda,
            )
            ax.bar_label(barras, fmt="%.2f", padding=3, fontsize=9)
        if len(series) > 1:
            ax.legend(loc="upper right", frameon=False)
        ax.set(title=titulo, ylabel=unidades, xticks=x, xticklabels=etiquetas)
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="y", alpha=0.2)
        ax.margins(y=0.23)
        figura.savefig(ruta / f"{nombre}.png", dpi=160)
        plt.close(figura)


def caracterizar(bases, tablas, figuras):
    residuos = bases["01_residuos"]
    lotes = bases["02_elaboracion_biol"]
    quimica = bases["03_composicion_biol"]
    for nombre, base in (
        ("caracterizacion_residuos", "01_residuos"),
        ("materiales_por_lote", "02_elaboracion_biol"),
        ("caracterizacion_quimica", "03_composicion_biol"),
    ):
        escribir_csv(tablas / f"{nombre}.csv", ESQUEMAS[base], bases[base])
    volumenes = []
    for fila in lotes:
        peso = float(fila["peso_residuo_kg"])
        volumen = float(fila["volumen_biol_obtenido_l"])
        volumenes.append({**fila, "litros_por_kg_residuo": round(volumen / peso, 4) if peso else None})
    escribir_csv(tablas / "volumen_biol_obtenido.csv",
                 "id_lote tipo_biol peso_residuo_kg volumen_biol_obtenido_l litros_por_kg_residuo", volumenes)
    peso = sum(float(r["peso_residuo_kg"]) for r in lotes)
    volumen = sum(float(r["volumen_biol_obtenido_l"]) for r in lotes)
    escribir_csv(tablas / "indicadores_descriptivos.csv", "indicador valor unidad", [
        {"indicador": "Peso total de residuos frutales aprovechados", "valor": peso, "unidad": "kg"},
        {"indicador": "Volumen total de biol obtenido", "valor": volumen, "unidad": "L"},
        {"indicador": "Litros de biol por kilogramo de residuo frutal",
         "valor": round(volumen / peso, 4) if peso else None, "unidad": "L/kg"},
    ])
    figuras.mkdir(parents=True, exist_ok=True)
    dibujar(quimica, figuras)
