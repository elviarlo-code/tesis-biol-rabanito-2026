"""Verifica la agregación y la inferencia exclusivamente con datos sintéticos."""

import json
from importlib import import_module

import pytest

from scripts.comun import ESQUEMAS, INCIDENCIA, configuracion, escribir_csv, leer_csv

analisis = import_module("scripts.04_analisis_factorial")
diseno = import_module("scripts.02_validar_datos").diseno


def test_preparacion_exige_pesos_completos_y_conserva_testigo(tmp_path):
    config = configuracion()
    unidades = list(diseno(config).values())
    cosecha, plantas = [], []
    archivo = "SINTETICO.xlsx"
    for unidad in unidades:
        unidad["numero_plantas"] = 3
        for j, peso in enumerate((8, 10, 0)):
            id_planta = f"P{len(plantas) + 1}"
            registro = {"id_planta": id_planta, "id_ue": unidad["id_ue"], "archivo_origen": archivo}
            plantas.append({**registro, "germinada": j < 2})
            cosecha.append({**registro, "peso_fresco_bulbo_g": peso})
    bases = tmp_path / "data/processed"
    for clave, filas in (("04_unidades_experimentales", unidades), ("05_plantas", plantas), ("07_cosecha", cosecha)):
        escribir_csv(bases / f"{clave}.csv", ESQUEMAS[clave], filas)
    reportes = tmp_path / "outputs/reports"
    escribir_csv(reportes / "inconsistencias.csv", INCIDENCIA, [])
    (reportes / "procedencia_excel.json").write_text(json.dumps({
        "archivo": archivo, "estado": "procesado", "sha256": "a" * 64,
    }))

    filas, resumen = analisis.preparar(tmp_path, config)
    assert resumen["macetas_factoriales"] == 27 and resumen["macetas_testigo"] == 1
    assert {r["rendimiento_g_maceta"] for r in filas} == {18}
    assert {r["plantas_no_germinadas"] for r in filas} == {1}
    assert (tmp_path / "outputs/analisis/preparacion_factorial.json").is_file()
    assert not (tmp_path / "outputs/tables/factorial").exists()
    cosecha[-1]["peso_fresco_bulbo_g"] = None
    escribir_csv(bases / "07_cosecha.csv", ESQUEMAS["07_cosecha"], cosecha)
    with pytest.raises(ValueError, match="Falta el peso fresco"):
        analisis.preparar(tmp_path, config)


@pytest.mark.parametrize("efecto_interaccion", [0, 12])
def test_anova_balanceado_y_familias_tukey(tmp_path, efecto_interaccion):
    from collections import Counter

    filas = [{"tratamiento": "TESTIGO", "es_testigo": True, analisis.RESPUESTA: 10000}]
    for i, biol in enumerate(("piña", "plátano", "papaya")):
        for j, dosis in enumerate((50, 100, 150)):
            for repeticion, ruido in enumerate((-2, 0, 2), 1):
                filas.append({
                    "id_ue": f"T{i + 1}C{j + 1}R{repeticion}",
                    "tratamiento": f"T{i + 1}C{j + 1}", "tipo_biol": biol, "dosis_ml_l": dosis,
                    "es_testigo": False, analisis.RESPUESTA: 20 + 4 * i + 2 * j + efecto_interaccion * i * j + ruido,
                })
    salida = analisis.ejecutar_analisis(tmp_path, filas, {"alfa": analisis.ALFA})
    anova = leer_csv(salida / "anova.csv")
    comparaciones = leer_csv(salida / "tukey.csv")
    supuestos = leer_csv(salida / "supuestos.csv")
    resumen = json.loads((tmp_path / "outputs/reports/factorial/resumen.json").read_text())
    p_interaccion = resumen["p_interaccion"]
    assert {r["termino"]: int(r["gl"]) for r in anova} == {"biol": 2, "dosis": 2, "biol × dosis": 4, "residual": 18}
    familias = Counter(r["familia"] for r in comparaciones)
    assert familias["tratamiento"] == 36
    esperado = {"tipo_biol": 3, "dosis_ml_l": 3} if efecto_interaccion == 0 else {}
    assert {k: n for k, n in familias.items() if k != "tratamiento"} == esperado
    assert (p_interaccion < analisis.ALFA) == bool(efecto_interaccion)
    assert all(0 <= float(r["p_ajustado"]) <= 1 for r in comparaciones)
    assert len(supuestos) == 2
    assert len(leer_csv(salida / "residuos.csv")) == 27
    assert all(r["n_macetas"] == "3" for r in leer_csv(salida / "medias_por_combinacion.csv"))
    figuras = tmp_path / "outputs/figures/factorial"
    esperadas = {"interaccion_biol_dosis.png", "tukey_combinaciones.png", "diagnosticos.png"}
    if efecto_interaccion == 0:
        esperadas.add("tukey_factores.png")
    assert {p.name for p in figuras.glob("*.png")} == esperadas
