"""Pruebas con un libro sintético de estructura equivalente al original."""

import json
from hashlib import sha256
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook

from run_pipeline import ejecutar, seleccionar_excel
from scripts.comun import CORRECCION, configuracion, escribir_csv, leer_csv


@pytest.fixture
def entrada_sintetica(tmp_path):
    config = configuracion()
    nombres = config["hojas"]
    raw = tmp_path / "entrada_sintetica"
    raw.mkdir()
    libro = Workbook()
    datos = libro.active
    datos.title = nombres["catalogo"]
    datos.append(["t1", "Piña", None, "c1", 50, None, "c0", 0])
    datos.append(["t2", "Plátano", None, "c2", 100])
    datos.append(["t3", "Papaya", None, "c3", 150])
    crecimiento = libro.create_sheet(nombres["crecimiento"])
    cabecera = [
        "id", "Tratamiento", "concentracion", "Repetición", "Muestra", "Plantas",
        "codio", "Altura de planta\n(mm)", "Número de hojas", "Semana", "Tipo de Biol",
    ]
    crecimiento.append([None, "SINTÉTICO. Datos de prueba"])
    crecimiento.append(cabecera)
    crecimiento.append([None, "t1", "c1", "r1", "m1", "p4", "=CONCATENATE(B3,C3,D3,F3)",
                        "17,5", 3, "19/10/2026", "piña"])
    crecimiento.append([None, "SINTÉTICO. Segundo bloque"])
    crecimiento.append(cabecera)
    crecimiento.append([None, "T1", "C1", "R1", "M1", "P4", None, "=15+4", 5, "2026-10-29", "Piña"])
    cosecha = libro.create_sheet(nombres["cosecha"])
    cosecha.append(["id", "trat", "conc", "repeticion", "planta", "codigo",
                    "dia_raiz_mm", "alt_raiz_mm", "dia_bulb_mm", "peso_bulbo", "observación"])
    cosecha.append([4, "T1", "C1", "R1", "p4", "=CONCATENATE(B2,C2,D2,E2)", 4.1, 50, 3.1])
    libro.save(seleccionar_excel(raw, config["version_excel_predeterminada"]))
    return raw, config


def test_importa_fichas_y_reconstruye_codigo(entrada_sintetica, tmp_path):
    raw, config = entrada_sintetica
    ejecutar(raw, tmp_path, "importacion", config)
    interim = tmp_path / "data/interim"
    registros = leer_csv(interim / "crecimiento_importado.csv")
    assert [r["fila_origen"] for r in registros] == ["3", "6"]
    assert registros[0]["codigo_excel"] == "T1C1R1P4"
    assert registros[0]["codigo_original"] == "p4"
    assert registros[0]["altura_mm"] == "17.5"
    assert [r["dds"] for r in registros] == ["14", "24"]
    assert registros[1]["altura_mm"] == "NA"
    assert len(leer_csv(interim / "catalogo_excel.csv")) == 7
    assert {r["accion"] for r in leer_csv(interim / "formulas_excel.csv")} == {
        "reconstruido_desde_campos", "pendiente_de_verificacion",
    }


def test_correccion_con_preservacion_del_original(entrada_sintetica, tmp_path):
    raw, config = entrada_sintetica
    ruta_original = seleccionar_excel(raw, config["version_excel_predeterminada"])
    original = ruta_original.read_bytes()
    cambio = {
        "archivo": ruta_original.name, "hoja": config["hojas"]["crecimiento"],
        "fila": "6", "campo": "altura_mm", "valor_original": "=15+4", "valor_corregido": "19",
        "motivo": "SINTÉTICO. Valor comprobado", "responsable": "Equipo de pruebas", "fecha": "2026-11-27",
    }
    escribir_csv(raw / "correcciones.csv", CORRECCION, [
        {**cambio, "archivo": "bases_de_datos_02.xlsx", "valor_corregido": "21"},
        cambio,
    ])
    bases, incidencias = ejecutar(raw, tmp_path, "validacion", config)
    assert bases["06_crecimiento"][1]["altura_mm"] == 19
    assert "FORMULA_NO_VERIFICADA" not in {r["codigo"] for r in incidencias}
    assert leer_csv(tmp_path / "data/interim/correcciones_aplicadas.csv") == [cambio]
    assert ruta_original.read_bytes() == original
    assert "=15+4" in (tmp_path / "data/interim/registros_originales.csv").read_text()
    escribir_csv(raw / "correcciones.csv", CORRECCION, [{**cambio, "valor_original": "18"}])
    with pytest.raises(ValueError, match="valor original no coincide"):
        ejecutar(raw, tmp_path, "validacion", config)


def test_sin_excel_genera_productos_disponibles(tmp_path):
    bases, incidencias = ejecutar(Path(tmp_path / "sin_excel"), tmp_path)
    assert len(bases["03_composicion_biol"]) == 3
    assert bases["05_plantas"] == bases["06_crecimiento"] == bases["07_cosecha"] == []
    procedencia = json.loads((tmp_path / "outputs/reports/procedencia_excel.json").read_text())
    assert procedencia["estado"] == "ausente" and procedencia["sha256"] is None
    assert [r["codigo"] for r in incidencias] == ["ARCHIVO_AUSENTE"]
    assert (tmp_path / "outputs/figures/ce_reportada_biol.png").stat().st_size > 0



def test_seleccion_explicita_y_procedencia(entrada_sintetica, tmp_path):
    entrada, config = entrada_sintetica
    primera = seleccionar_excel(entrada, "01")
    segunda = seleccionar_excel(entrada, "02")
    libro = load_workbook(primera)
    libro[config["hojas"]["crecimiento"]]["H3"] = 27
    libro.save(segunda)
    libro.close()
    bases, _ = ejecutar(entrada, tmp_path, "validacion", config, version="02")
    assert bases["06_crecimiento"][0]["altura_mm"] == 27
    assert bases["06_crecimiento"][0]["archivo_origen"] == segunda.name
    assert bases["07_cosecha"][0]["fecha_cosecha"] == "2026-11-24"
    procedencia = json.loads((tmp_path / "outputs/reports/procedencia_excel.json").read_text())
    assert (procedencia["archivo"], procedencia["version"]) == (segunda.name, "02")
    assert procedencia["sha256"] == sha256(segunda.read_bytes()).hexdigest()
    assert procedencia["sha256"] != sha256(primera.read_bytes()).hexdigest()
    assert procedencia["fecha_procesamiento"] and procedencia["zona_horaria"] == "America/Lima"
    assert procedencia["estado"] == "procesado"
    with pytest.raises(FileNotFoundError, match="bases_de_datos_03"):
        ejecutar(entrada, tmp_path, "validacion", config, version="03")
    with pytest.raises(ValueError, match="dos dígitos"):
        seleccionar_excel(entrada, "../01")


def test_conserva_y_senala_fecha_individual_en_conflicto(entrada_sintetica, tmp_path):
    entrada, config = entrada_sintetica
    ruta = seleccionar_excel(entrada, "01")
    libro = load_workbook(ruta)
    cosecha = libro[config["hojas"]["cosecha"]]
    cosecha["L1"] = "Fecha de cosecha"
    cosecha["L2"] = "2026-10-24"
    libro.save(ruta)
    libro.close()
    bases, incidencias = ejecutar(entrada, tmp_path, "validacion", config, version="01")
    assert bases["07_cosecha"][0]["fecha_cosecha"] == "2026-10-24"
    assert {"FECHA_COSECHA_DIFIERE_CONFIRMADA", "POSTERIOR_COSECHA_EN_FICHA"} <= {
        r["codigo"] for r in incidencias
    }
