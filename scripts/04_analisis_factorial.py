"""Prepara rendimiento por maceta y ejecuta el ANOVA solamente cuando se solicita."""

import argparse
import json
from collections import defaultdict
from importlib import import_module
from itertools import combinations
from math import fsum, isclose, isfinite, sqrt
from pathlib import Path

from scripts.comun import ESQUEMAS, RAIZ, configuracion, escribir_csv, leer_csv, representar

ALFA = 0.05
RESPUESTA = "rendimiento_g_maceta"
CAMPOS_MACETA = (
    f"id_ue tratamiento tipo_biol dosis_ml_l repeticion es_testigo plantas_registradas "
    f"plantas_no_germinadas {RESPUESTA}"
)
CAMPOS_TUKEY = "familia grupo_a grupo_b diferencia_g_maceta limite_inferior limite_superior p_ajustado"


def indexar(filas, campo):
    indice = {}
    for fila in filas:
        valor = fila[campo]
        if valor in indice:
            raise ValueError(f"{campo} repetido en la base normalizada: {valor}")
        indice[valor] = fila
    return indice


def validar_procedencia(raiz, config):
    reportes = raiz / "outputs/reports"
    procedencia = json.loads((reportes / "procedencia_excel.json").read_text(encoding="utf-8"))
    if procedencia["estado"] != "procesado" or not procedencia["sha256"]:
        raise ValueError("Se requiere un Excel procesado con procedencia registrada.")
    if config.get("unidad_experimental_confirmada") != "maceta":
        raise ValueError("El rendimiento agrupado requiere confirmar la maceta como unidad experimental.")

    hojas = config["hojas"]
    fichas_para_rendimiento = {hojas[k] for k in ("germinacion", "cosecha", "cosecha_revisada")}
    codigos_bloqueantes = {"ASIGNACION_PLANTA", "TRATAMIENTO_FUERA_CATALOGO", "GERMINACION_DIFIERE_COSECHA"}
    bloqueos = [
        r["id_incidencia"] for r in leer_csv(reportes / "inconsistencias.csv")
        if r["codigo"].startswith("CATALOGO_")
        or r["codigo"] in codigos_bloqueantes
        or (r["codigo"] == "CLAVE_DUPLICADA" and r["hoja"] in fichas_para_rendimiento)
    ]
    if bloqueos:
        raise ValueError(f"Resolver las incidencias que afectan el rendimiento por maceta: {', '.join(bloqueos)}")
    return procedencia


def rendimiento_por_maceta(raiz, config, archivo):
    bases = raiz / "data/processed"
    unidades = indexar(leer_csv(bases / "04_unidades_experimentales.csv", ESQUEMAS["04_unidades_experimentales"]), "id_ue")
    plantas = indexar(leer_csv(bases / "05_plantas.csv", ESQUEMAS["05_plantas"]), "id_planta")
    cosecha = indexar(leer_csv(bases / "07_cosecha.csv", ESQUEMAS["07_cosecha"]), "id_planta")
    diseno = import_module("scripts.02_validar_datos").diseno(config)
    if unidades.keys() != diseno.keys():
        raise ValueError("Las macetas registradas deben coincidir con las unidades previstas en el diseño.")
    if plantas.keys() != cosecha.keys():
        raise ValueError("Las fichas de plantas y cosecha tienen identificadores diferentes.")

    pesos_por_ue = defaultdict(list)
    no_germinadas = defaultdict(int)
    for id_planta, planta in plantas.items():
        registro = cosecha[id_planta]
        id_ue = planta["id_ue"]
        if (id_ue not in unidades or id_ue != registro["id_ue"]
                or planta["archivo_origen"] != archivo or registro["archivo_origen"] != archivo):
            raise ValueError(f"Asignación o procedencia inconsistente para {id_planta}.")
        valor = registro["peso_fresco_bulbo_g"]
        if valor == "NA":
            raise ValueError(f"Falta el peso fresco de {id_planta}.")
        peso = float(valor)
        if not isfinite(peso) or peso < 0:
            raise ValueError(f"Peso fresco inválido para {id_planta}: {valor}")
        germinada = planta["germinada"]
        if germinada not in {"true", "false"} or germinada == "false" and peso != 0:
            raise ValueError(f"Revisar la germinación y el peso fresco de {id_planta}.")
        pesos_por_ue[id_ue].append(peso)
        no_germinadas[id_ue] += germinada == "false"

    filas = []
    for id_ue, esperado in diseno.items():
        unidad, pesos = unidades[id_ue], pesos_por_ue[id_ue]
        campos = ("tratamiento", "tipo_biol", "dosis_ml_l", "repeticion", "es_testigo")
        if any(unidad[c] != representar(esperado[c]) for c in campos):
            raise ValueError(f"Los factores de {id_ue} difieren del diseño.")
        if len(pesos) != config["plantas_por_ue"] or unidad["numero_plantas"] != str(len(pesos)):
            raise ValueError(f"{id_ue} debe tener {config['plantas_por_ue']} plantas con peso registrado.")
        filas.append({
            "id_ue": id_ue, **{c: esperado[c] for c in campos},
            "plantas_registradas": len(pesos), "plantas_no_germinadas": no_germinadas[id_ue],
            RESPUESTA: fsum(pesos),
        })
    return filas


def guardar_json(ruta, datos):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def preparar(raiz, config):
    procedencia = validar_procedencia(raiz, config)
    filas = rendimiento_por_maceta(raiz, config, procedencia["archivo"])
    destino = raiz / "outputs/analisis"
    escribir_csv(destino / "rendimiento_por_maceta.csv", CAMPOS_MACETA, filas)
    n_testigo = sum(fila["es_testigo"] for fila in filas)
    resumen = {
        "procedencia": procedencia,
        "unidad_experimental": "maceta",
        "variable_respuesta": RESPUESTA,
        "macetas_factoriales": len(filas) - n_testigo,
        "macetas_testigo": n_testigo,
        "alfa": ALFA,
    }
    guardar_json(destino / "preparacion_factorial.json", resumen)
    return filas, resumen


def tukey(tabla, campo, mse, gl, alfa):
    from scipy.stats import studentized_range

    grupos = tabla.groupby(campo)[RESPUESTA].agg(["mean", "count"])
    if grupos["count"].nunique() != 1:
        raise ValueError("Esta comparación Tukey requiere grupos balanceados.")
    error = sqrt(mse / grupos["count"].iloc[0])
    margen = float(studentized_range.ppf(1 - alfa, len(grupos), gl)) * error
    for a, b in combinations(grupos.index, 2):
        diferencia = float(grupos.at[a, "mean"] - grupos.at[b, "mean"])
        yield {
            "familia": campo, "grupo_a": a, "grupo_b": b,
            "diferencia_g_maceta": diferencia,
            "limite_inferior": diferencia - margen, "limite_superior": diferencia + margen,
            "p_ajustado": float(studentized_range.sf(abs(diferencia) / error, len(grupos), gl)),
        }


def ajustar(filas, alfa=ALFA):
    import pandas as pd
    from scipy.stats import levene, shapiro
    from statsmodels.formula.api import ols
    from statsmodels.stats.anova import anova_lm

    tabla = pd.DataFrame([r for r in filas if not r["es_testigo"]])
    modelo = ols(f"{RESPUESTA} ~ C(tipo_biol) * C(dosis_ml_l)", data=tabla).fit()
    mse = float(modelo.mse_resid)
    if not isfinite(mse) or isclose(mse, 0.0, abs_tol=1e-12):
        raise ValueError("La variación residual no permite calcular ANOVA y Tukey.")
    anova = anova_lm(modelo, typ=2)
    nombres = {
        "C(tipo_biol)": "biol", "C(dosis_ml_l)": "dosis",
        "C(tipo_biol):C(dosis_ml_l)": "biol × dosis", "Residual": "residual",
    }
    terminos = []
    for termino, fila in anova.iterrows():
        sc = float(fila["sum_sq"])
        es_efecto = termino != "Residual"
        terminos.append({
            "termino": nombres[termino], "suma_cuadrados": sc,
            "gl": int(fila["df"]), "cuadrado_medio": sc / float(fila["df"]),
            "f": float(fila["F"]) if es_efecto else None,
            "p": float(fila["PR(>F)"]) if es_efecto else None,
            "eta_cuadrado_parcial": sc / (sc + modelo.ssr) if es_efecto else None,
        })
    interaccion = float(anova.at["C(tipo_biol):C(dosis_ml_l)", "PR(>F)"])
    comparaciones = list(tukey(tabla, "tratamiento", mse, modelo.df_resid, alfa))
    if interaccion >= alfa:
        for factor in ("tipo_biol", "dosis_ml_l"):
            comparaciones.extend(tukey(tabla, factor, mse, modelo.df_resid, alfa))

    celdas = [g[RESPUESTA] for _, g in tabla.groupby("tratamiento")]
    supuestos = []
    for nombre, prueba in (("Shapiro-Wilk en residuos", shapiro(modelo.resid)),
                           ("Levene por combinación", levene(*celdas, center="median"))):
        supuestos.append({
            "prueba": nombre, "estadistico": float(prueba.statistic) if isfinite(prueba.statistic) else None,
            "p": float(prueba.pvalue) if isfinite(prueba.pvalue) else None,
        })
    medias = (
        tabla.groupby(["tratamiento", "tipo_biol", "dosis_ml_l"])[RESPUESTA]
        .agg(n_macetas="size", media_g_maceta="mean", de_g_maceta="std", minimo_g_maceta="min", maximo_g_maceta="max")
        .reset_index()
        .to_dict("records")
    )
    residuos = tabla[["id_ue", "tratamiento", RESPUESTA]].assign(
        ajustado_g_maceta=modelo.fittedvalues, residuo_g_maceta=modelo.resid,
    ).to_dict("records")
    return {
        "anova": terminos, "tukey": comparaciones, "supuestos": supuestos,
        "p_interaccion": interaccion, "medias": medias, "residuos": residuos,
    }


def ejecutar_analisis(raiz, filas, preparacion):
    from scripts.graficos_factorial import graficar

    alfa = preparacion["alfa"]
    resultados = ajustar(filas, alfa)
    tablas = raiz / "outputs/tables/factorial"
    escribir_csv(tablas / "anova.csv", "termino suma_cuadrados gl cuadrado_medio f p eta_cuadrado_parcial", resultados["anova"])
    escribir_csv(tablas / "tukey.csv", CAMPOS_TUKEY, resultados["tukey"])
    escribir_csv(tablas / "supuestos.csv", "prueba estadistico p", resultados["supuestos"])
    escribir_csv(
        tablas / "medias_por_combinacion.csv",
        "tratamiento tipo_biol dosis_ml_l n_macetas media_g_maceta de_g_maceta minimo_g_maceta maximo_g_maceta",
        resultados["medias"],
    )
    escribir_csv(
        tablas / "residuos.csv", f"id_ue tratamiento {RESPUESTA} ajustado_g_maceta residuo_g_maceta",
        resultados["residuos"],
    )
    graficar(resultados, raiz / "outputs/figures/factorial", alfa)
    resumen = {
        **preparacion,
        "p_interaccion": resultados["p_interaccion"],
        "efectos_significativos": [r["termino"] for r in resultados["anova"] if r["p"] is not None and r["p"] < alfa],
        "comparaciones_tukey": len(resultados["tukey"]),
        "comparaciones_tukey_significativas": sum(r["p_ajustado"] < alfa for r in resultados["tukey"]),
    }
    guardar_json(raiz / "outputs/reports/factorial/resumen.json", resumen)
    return tablas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, default=RAIZ, help="Raíz de los productos de run_pipeline.py.")
    parser.add_argument("--ejecutar", action="store_true", help="Calcular ANOVA factorial y comparaciones de Tukey.")
    opciones = parser.parse_args()
    try:
        filas, resumen = preparar(opciones.raiz, configuracion())
        if opciones.ejecutar:
            destino = ejecutar_analisis(opciones.raiz, filas, resumen)
            print(f"Tablas factoriales en {destino}")
            print(f"Figuras factoriales en {opciones.raiz / 'outputs/figures/factorial'}")
        else:
            print(f"Base preparada con {resumen['macetas_factoriales']} macetas factoriales "
                  f"y {resumen['macetas_testigo']} del testigo para descripción.")
    except (FileNotFoundError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
