"""Pruebas del diseño, claves y reportes con registros sintéticos."""

from importlib import import_module

import pytest
from openpyxl import load_workbook

from run_pipeline import ejecutar
from scripts.comun import APLICACION, Incidencias, configuracion, dds, escribir_csv, leer_csv

validacion = import_module("scripts.02_validar_datos")


def fila_crecimiento(planta, fila, **cambios):
    return {
        "archivo_origen": "SINTETICO.xlsx", "hoja_origen": "inst_002", "fila_origen": fila,
        "id_planta": planta, "id_ue": "T1C1R1", "fecha": "2026-10-29", "evaluacion": "E03",
        "altura_mm": 0, "numero_hojas": 3, "tipo_biol_original": "PIÑA",
        "tratamiento": "T1", "concentracion_codigo": "C1", "codigo_original": planta,
        **cambios,
    }


def test_claves_duplicadas_y_medicion_incompatible():
    config = configuracion()
    incidencias = Incidencias()
    filas = [
        fila_crecimiento("P4", 2), fila_crecimiento("P4", 3, altura_mm=10),
        fila_crecimiento("P5", 4, id_ue="T0C1R1", altura_mm=None),
        fila_crecimiento("P6", 5, altura_mm=11),
    ]
    resultado = validacion.validar_filas(filas, "crecimiento", config, validacion.diseno(config), incidencias)
    assert [r["id_planta"] for r in resultado] == ["P6"]
    codigos = [r["codigo"] for r in incidencias.filas]
    assert codigos.count("CLAVE_DUPLICADA") == 2
    assert {"ALTURA_CERO_CON_HOJAS", "UNIDAD_FUERA_DISENO", "MEDICION_FALTANTE"} <= set(codigos)
    assert not any(codigo.startswith("POSTERIOR_COSECHA") for codigo in codigos)


def test_cruce_de_repeticiones_y_germinacion():
    incidencias = Incidencias()
    crecimiento = fila_crecimiento("P4", 2, altura_mm=17)
    cosecha = {
        **crecimiento, "id_ue": "T1C1R2", "hoja_origen": "inst _003",
        "fecha_cosecha": None, "estado_planta": "no_germinada_reportada", "motivo": "No germinó",
        **dict.fromkeys(("diametro_raiz_mm", "longitud_raiz_mm", "diametro_bulbo_mm", "peso_fresco_bulbo_g")),
    }
    plantas = validacion.validar_cruces({"crecimiento": [crecimiento], "cosecha": [cosecha]}, incidencias, "2026-11-24")
    assert plantas[0]["id_ue"] is None
    assert plantas[0]["germinada"] is False
    assert {r["codigo"] for r in incidencias.filas} == {"ASIGNACION_PLANTA", "NO_GERMINADA_CON_REGISTRO"}


def test_detecta_series_coincidentes():
    config = configuracion()
    incidencias = Incidencias()
    filas = [
        fila_crecimiento(p, i + 2, fecha=fecha, altura_mm=10 + j)
        for i, p in enumerate(("P4", "P5"))
        for j, fecha in enumerate(("2026-10-19", "2026-10-24"))
    ]
    validacion.revisar_bloques(filas, config, "SINTETICO.xlsx", incidencias)
    assert sum(r["codigo"] == "SERIE_COINCIDENTE" for r in incidencias.filas) == 2


def test_calendario_y_confirmacion(tmp_path):
    config = configuracion()
    unidades = validacion.diseno(config)
    assert len(unidades) == 28
    assert sum(u["es_testigo"] for u in unidades.values()) == 1
    registro = {
        "id_ue": "T1C1R1", "fecha": "2026-11-23", "dosis_ml_l": 50,
        "volumen_solucion_ml": 100, "metodo_aplicacion": "Riego",
        "evidencia": "SINTÉTICO. Ficha de prueba", "observaciones": "Aplicación registrada",
    }
    ruta = tmp_path / "aplicaciones_confirmadas.csv"
    escribir_csv(ruta, APLICACION, [registro])
    eventos = list(validacion.generar_aplicaciones(config, unidades, tmp_path))
    assert len(eventos) == 162
    assert {r["dds"] for r in eventos} == {14, 21, 28, 35, 42, 49}
    assert {r["fecha"] for r in eventos} == {
        "2026-10-19", "2026-10-26", "2026-11-02", "2026-11-09", "2026-11-16", "2026-11-23",
    }
    pendientes_finales = [r for r in eventos if r["fecha"] == "2026-11-23" and r["estado_aplicacion"] == "programada"]
    assert len(pendientes_finales) == 26
    assert all("requiere confirmación específica" in r["observaciones"] for r in pendientes_finales)
    assert len({r["id_aplicacion"] for r in eventos}) == len(eventos)
    confirmados = [r for r in eventos if r["estado_aplicacion"] == "confirmada"]
    assert len(confirmados) == 1 and confirmados[0]["volumen_solucion_ml"] == "100"
    escribir_csv(ruta, APLICACION, [registro, registro])
    with pytest.raises(ValueError, match="duplicado"):
        list(validacion.generar_aplicaciones(config, unidades, tmp_path))


def test_reporte_idempotente_y_ausencia_explicita(tmp_path):
    raw = tmp_path / "sin_excel"
    ejecutar(raw, tmp_path, "validacion")
    reportes = tmp_path / "outputs/reports"
    antes = {p.name: p.read_bytes() for p in reportes.iterdir()}
    ejecutar(raw, tmp_path, "validacion")
    assert antes == {p.name: p.read_bytes() for p in reportes.iterdir()}
    libro = load_workbook(reportes / "reporte_validacion.xlsx", read_only=True)
    assert set(libro.sheetnames) == {"inconsistencias", "registros_duplicados",
                                     "registros_pendientes_revision", "resumen_disponibilidad"}
    libro.close()
    resumen = leer_csv(reportes / "resumen_disponibilidad.csv")[0]
    assert resumen["filas"] == "0" and resumen["combinaciones_sin_fila"] == "504"



def test_respeta_fecha_confirmada_y_detecta_fecha_posterior():
    config = configuracion()
    cosecha = config["fecha_cosecha_confirmada"]
    assert dds(cosecha, config["fecha_siembra"]) == config["duracion_experimento_dds"] == 50
    incidencias = Incidencias()
    validacion.validar_crecimiento(fila_crecimiento("P4", 2, altura_mm=17), config, incidencias)
    validacion.validar_crecimiento(
        fila_crecimiento("P4", 3, fecha="2026-11-25", evaluacion=None, altura_mm=18), config, incidencias,
    )
    posteriores = [r for r in incidencias.filas if r["codigo"] == "POSTERIOR_COSECHA_CONFIRMADA"]
    assert [r["fila"] for r in posteriores] == [3]
