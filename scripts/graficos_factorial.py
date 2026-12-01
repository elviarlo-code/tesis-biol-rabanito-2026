"""Figuras del rendimiento por maceta para el ANOVA factorial y Tukey."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from scipy.stats import probplot

COLORES = ("#176087", "#AD531D", "#6D5698")
NEUTRO = "#526579"
GUIA = "#8A96A2"


def guardar(figura, ruta):
    figura.savefig(ruta, dpi=180, facecolor="white")
    plt.close(figura)


def quitar_bordes(eje):
    eje.spines[["top", "right"]].set_visible(False)
    eje.set_axisbelow(True)


def interaccion(medias, residuos, ruta):
    figura, eje = plt.subplots(figsize=(7.5, 4.9), layout="constrained")
    dosis = sorted({r["dosis_ml_l"] for r in medias})
    bioles = dict.fromkeys(r["tipo_biol"] for r in medias)
    for i, (biol, marcador, color) in enumerate(zip(bioles, ("o", "s", "^"), COLORES)):
        grupo = [r for r in medias if r["tipo_biol"] == biol]
        medias_por_dosis = {r["dosis_ml_l"]: r["media_g_maceta"] for r in grupo}
        codigo_por_dosis = {r["dosis_ml_l"]: r["tratamiento"] for r in grupo}
        for concentracion in dosis:
            macetas = [r["rendimiento_g_maceta"] for r in residuos if r["tratamiento"] == codigo_por_dosis[concentracion]]
            centro = concentracion + 2.4 * (i - 1)
            posiciones = [centro + 0.75 * (j - (len(macetas) - 1) / 2) for j in range(len(macetas))]
            eje.scatter(posiciones, macetas, color=color, marker=marcador, alpha=0.3, s=27, zorder=2)
        eje.plot(dosis, [medias_por_dosis[d] for d in dosis], label=biol.capitalize(),
                 color=color, marker=marcador, linewidth=2.1, markersize=6, zorder=3)
    eje.set(xlabel="Dosis de biol (mL/L)", ylabel="Peso fresco total (g/maceta)", xticks=dosis)
    eje.legend(title="Tipo de biol", frameon=False, loc="best")
    eje.grid(axis="y", alpha=0.22)
    quitar_bordes(eje)
    figura.suptitle("Rendimiento por dosis y tipo de biol", fontsize=14, fontweight="bold")
    figura.supxlabel("Puntos tenues para cada maceta · Líneas de medias por combinación", fontsize=9, color=NEUTRO)
    guardar(figura, ruta)


def intervalos(eje, filas, etiqueta, alfa):
    orden = list(reversed(filas))
    for i, fila in enumerate(orden):
        color = COLORES[0] if fila["p_ajustado"] < alfa else NEUTRO
        media = fila["diferencia_g_maceta"]
        error = [[media - fila["limite_inferior"]], [fila["limite_superior"] - media]]
        eje.errorbar(media, i, xerr=error, fmt="o", markersize=3.4, capsize=2,
                     color=color, linewidth=1.15)
    eje.set_yticks(range(len(orden)), [f"{etiqueta(r['grupo_a'])} − {etiqueta(r['grupo_b'])}" for r in orden])
    eje.axvline(0, color=GUIA, linewidth=1, linestyle="--")
    eje.grid(axis="x", alpha=0.2)
    eje.tick_params(axis="y", labelsize=8.4, length=0)
    eje.set_ylim(-0.65, len(orden) - 0.35)
    quitar_bordes(eje)


def comparaciones_tukey(filas, medias, ruta, alfa):
    familia_tratamiento = [r for r in filas if r["familia"] == "tratamiento"]
    nombres = {r["tratamiento"]: f"{r['tipo_biol'].capitalize()} {r['dosis_ml_l']}" for r in medias}
    nivel = f"{100 * (1 - alfa):g} %"
    figura, eje = plt.subplots(figsize=(8.1, 1.5 + 0.28 * len(familia_tratamiento)), layout="constrained")
    intervalos(eje, familia_tratamiento, nombres.__getitem__, alfa)
    eje.set_xlabel(f"Diferencia de medias (g/maceta) · IC simultáneos del {nivel}")
    eje.set_title("Dosis en mL/L", loc="left", fontsize=9, color=NEUTRO)
    figura.suptitle("Tukey entre combinaciones de biol y dosis", fontsize=14, fontweight="bold")
    guardar(figura, ruta / "tukey_combinaciones.png")

    factores = [r for r in filas if r["familia"] != "tratamiento"]
    figura_factores = ruta / "tukey_factores.png"
    if not factores:
        figura_factores.unlink(missing_ok=True)
        return
    figura, ejes = plt.subplots(2, figsize=(7.1, 4.8), sharex=True, layout="constrained")
    for eje, campo, titulo, etiqueta in (
        (ejes[0], "tipo_biol", "Tipo de biol", str.capitalize),
        (ejes[1], "dosis_ml_l", "Dosis de biol", lambda dosis: f"{dosis} mL/L"),
    ):
        intervalos(eje, [r for r in factores if r["familia"] == campo], etiqueta, alfa)
        eje.set_title(titulo, loc="left", fontsize=10)
    ejes[1].set_xlabel(f"Diferencia de medias (g/maceta) · IC simultáneos del {nivel} por factor")
    figura.suptitle("Tukey para medias marginales", fontsize=14, fontweight="bold")
    guardar(figura, figura_factores)


def diagnosticos(residuos, ruta):
    figura, (izq, der) = plt.subplots(1, 2, figsize=(9, 4.2), layout="constrained")
    valores = [r["residuo_g_maceta"] for r in residuos]
    ajustados = [r["ajustado_g_maceta"] for r in residuos]
    izq.scatter(ajustados, valores, color=COLORES[0], s=26, alpha=0.8)
    izq.axhline(0, color=GUIA, linewidth=1, linestyle="--")
    izq.set(title="Residuos frente a ajustados", xlabel="Valor ajustado (g/maceta)", ylabel="Residuo (g/maceta)")
    (teoricos, ordenados), (pendiente, intercepto, _) = probplot(valores)
    der.plot(teoricos, intercepto + pendiente * teoricos, linestyle="--", color=GUIA)
    der.scatter(teoricos, ordenados, color=COLORES[0], s=26, alpha=0.8)
    der.set(title="Gráfico Q–Q normal", xlabel="Cuantil teórico", ylabel="Residuo ordenado (g/maceta)")
    for eje in (izq, der):
        eje.grid(alpha=0.18)
        quitar_bordes(eje)
    figura.suptitle("Diagnóstico del modelo factorial", fontsize=14, fontweight="bold")
    guardar(figura, ruta)


def graficar(resultados, ruta, alfa):
    ruta.mkdir(parents=True, exist_ok=True)
    interaccion(resultados["medias"], resultados["residuos"], ruta / "interaccion_biol_dosis.png")
    comparaciones_tukey(resultados["tukey"], resultados["medias"], ruta, alfa)
    diagnosticos(resultados["residuos"], ruta / "diagnosticos.png")
