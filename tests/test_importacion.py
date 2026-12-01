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
    config["version_excel_predeterminada"] = "01"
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


def test_importa_germinacion_y_conserva_codigos_discrepantes(tmp_path):
    config = configuracion()
    hojas = config["hojas"]
    entrada = tmp_path / "entrada_sintetica"
    entrada.mkdir()
    libro = Workbook()
    datos = libro.active
    datos.title = hojas["catalogo"]
    datos.append(["Factor_(a)", "Factor_(a)", "Factor b", "Factor b_ml", "Tratamientos_axb", "Combinación"])
    datos.append(["Testigo", "p0", "c0", 0, "T0", "p0c0"])
    datos.append(["Piña", "pi", "c1", 50, "T1", "pic1"])
    datos.append(["Plátano", "pl", "c2", 100, "T2", "pic2"])
    datos.append(["Papaya", "pa", "c3", 150, "T3", "pic3"])
    for tratamiento, combinacion in enumerate(("plc1", "plc2", "plc3", "pac1", "pac2", "pac3"), 4):
        datos.append([None, None, None, None, f"T{tratamiento}", combinacion])

    germinacion = libro.create_sheet(hojas["germinacion"])
    germinacion.append(["id", "trat", "biol", "conc", "repeticion", "planta", "codigo", "Germinación"])
    crecimiento = libro.create_sheet(hojas["crecimiento"])
    crecimiento.append(["Tratamiento", "biol", "concentracion", "Repetición", "Muestra", "Plantas",
                        "codigo", "Altura de planta\n(mm)", "Número de hojas", "Semana", "Tipo de Biol"])
    cosecha = libro.create_sheet(hojas["cosecha_revisada"])
    cosecha.append(["id", "trat", "biol", "conc", "repeticion", "planta", "codigo",
                    "dia_raiz_mm", "alt_raiz_mm", "dia_bulb_mm", "peso_bulbo", "observación"])
    for n, planta, germino, altura, hojas_n, peso in (
        (4, "p4", "Sí", 17.5, 3, 23.5), (5, "p5", "no", 0, 0, 0), (6, "p6", "no", 11, 2, 0),
    ):
        identidad = ["T4", "pi", "C2", "R1", planta]
        codigo = f"pic2r1{planta}"
        germinacion.append([n, *identidad, codigo, germino])
        crecimiento.append([*identidad[:4], "m1", planta, codigo, altura, hojas_n, "2026-10-19", "piña"])
        cosecha.append([n, *identidad, codigo, 2 if peso else 0, 40 if peso else 0, 1 if peso else 0, peso])
    libro.save(seleccionar_excel(entrada, "03"))
    libro.close()

    bases, incidencias = ejecutar(entrada, tmp_path, "validacion", config, version="03")
    assert {(u["id_ue"], u["tratamiento_excel"]) for u in bases["04_unidades_experimentales"]} == {("T1C2R1", "T4")}
    plantas = bases["05_plantas"]
    assert [p["germinada"] for p in plantas] == [True, False, False]
    assert [p["fila_origen"] for p in plantas] == [2, 3, 4]
    assert {p["hoja_origen"] for p in plantas} == {hojas["germinacion"]}
    assert [r["estado_registro"] for r in bases["06_crecimiento"]] == [
        "registrado", "no_germinada", "pendiente_revision",
    ]
    assert [r["peso_fresco_bulbo_g"] for r in bases["07_cosecha"]] == [23.5, 0, 0]
    assert {r["hoja_origen"] for r in bases["07_cosecha"]} == {hojas["cosecha_revisada"]}
    assert [r["fila"] for r in incidencias if r["codigo"] == "NO_GERMINADA_CON_REGISTRO"] == [4]
    cruces = [r for r in incidencias if r["codigo"] == "CATALOGO_TRATAMIENTO_DIFIERE_FICHAS"]
    assert len(cruces) == 1 and "T4: catálogo plc1, fichas PIC2" in cruces[0]["descripcion"]
    resumen = leer_csv(tmp_path / "outputs/reports/resumen_disponibilidad.csv")
    assert any(r["base"] == "germinacion" and r["tratamiento"] == "NA" and r["observados"] == "3" for r in resumen)


def test_importa_peso_gr_sin_columna_de_diametro_de_bulbo(entrada_sintetica, tmp_path):
    entrada, config = entrada_sintetica
    ruta_anterior = seleccionar_excel(entrada, "01")
    libro = load_workbook(ruta_anterior)
    cosecha = libro[config["hojas"]["cosecha"]]
    cosecha.delete_cols(9)
    cosecha["I1"] = "peso_bulbo_gr"
    cosecha["I2"] = 24.5
    libro.save(seleccionar_excel(entrada, "04"))
    libro.close()

    bases, incidencias = ejecutar(entrada, tmp_path, "validacion", config, version="04")
    assert bases["07_cosecha"][0]["peso_fresco_bulbo_g"] == 24.5
    registro = leer_csv(tmp_path / "data/processed/07_cosecha.csv")[0]
    assert registro["diametro_bulbo_mm"] == "NA"
    assert not any("diametro_bulbo_mm" in r["descripcion"] for r in incidencias)
    resumen = leer_csv(tmp_path / "outputs/reports/resumen_disponibilidad.csv")
    assert "diametro_bulbo_mm" not in {r["variable"] for r in resumen}
