"""Importa las fichas de Excel y conserva la procedencia de cada valor."""

import json
import re
from io import BytesIO

from openpyxl import load_workbook

from scripts.comun import (
    CORRECCION, ESQUEMAS, FUENTE, MEDIDAS_COSECHA, MEDIDAS_CRECIMIENTO, RAIZ,
    dds, escribir_csv, fecha_iso, leer_csv, normalizar, representar, texto,
)

IDENTIDAD = {
    "tratamiento_original": ("tratamiento", "trat"),
    "concentracion_original": ("concentracion", "conc"),
    "repeticion_original": ("repeticion", "rep"),
    "codigo_original": ("plantas", "planta", "id planta"),
    "codigo_biol_original": ("biol",),
    "codigo_excel": ("codio", "codigo"),
}
GERMINACION = {**IDENTIDAD, "germinacion_original": ("germinacion",)}
CRECIMIENTO = {
    **IDENTIDAD,
    "muestra": ("muestra",),
    "fecha": ("semana", "fecha", "fecha de medicion"),
    "tipo_biol_original": ("tipo de biol",),
    "altura_mm": ("altura de planta mm", "altura mm", "altura de planta"),
    "numero_hojas": ("numero de hojas", "numero hojas"),
}
COSECHA = {
    **IDENTIDAD,
    "fecha_cosecha": ("fecha de cosecha", "fecha cosecha", "fecha"),
    "diametro_raiz_mm": ("dia raiz mm", "diametro raiz mm"),
    "longitud_raiz_mm": ("alt raiz mm", "longitud raiz mm"),
    "diametro_bulbo_mm": ("dia bulb mm", "diametro bulbo mm"),
    "peso_fresco_bulbo_g": ("peso bulbo", "peso bulbo g", "peso bulbo gr", "peso fresco bulbo g"),
    "observaciones": ("observacion", "observaciones"),
}
CLAVES = ("tratamiento_original", "concentracion_original", "repeticion_original", "codigo_original")
CORREGIBLES = {
    clase: set(columnas) - {"codigo_excel"}
    for clase, columnas in (("germinacion", GERMINACION), ("crecimiento", CRECIMIENTO), ("cosecha", COSECHA))
}
CODIGOS_ORIGINALES = "tratamiento_original codigo_biol_original concentracion_original repeticion_original codigo_original codigo_excel"
INTERIM = {
    "germinacion": f"id_planta id_ue germinada germinacion_original {FUENTE} {CODIGOS_ORIGINALES}",
    "crecimiento": f"{ESQUEMAS['06_crecimiento']} {CODIGOS_ORIGINALES} tipo_biol_original muestra",
    "cosecha": f"{ESQUEMAS['07_cosecha']} {CODIGOS_ORIGINALES}",
}


def columnas_de_ficha(hoja, cache, archivo, aliases, obligatorios):
    mapa_alias = {alias: campo for campo, opciones in aliases.items() for alias in opciones}
    columnas = None
    filas = []
    auditoria = []
    formulas = []
    for celdas in hoja.iter_rows():
        etiquetas = {mapa_alias.get(normalizar(c.value)): c.column for c in celdas if c.data_type != "f"}
        if set(CLAVES) <= etiquetas.keys():
            faltan = set(obligatorios) - etiquetas.keys()
            if faltan:
                raise ValueError(f"{hoja.title}, fila {celdas[0].row}: faltan columnas {sorted(faltan)}")
            columnas = {campo: columna for campo, columna in etiquetas.items() if campo}
            continue
        if columnas is None:
            continue
        seleccion = {campo: celdas[columna - 1] for campo, columna in columnas.items()}
        if all(c.value is None for c in seleccion.values()):
            continue
        fila = {"archivo_origen": archivo, "hoja_origen": hoja.title, "fila_origen": celdas[0].row}
        # Los títulos entre bloques se distinguen de una fila parcial por su falta de datos.
        presentes = {campo for campo, c in seleccion.items() if c.value is not None}
        if presentes == {"tratamiento_original"} and not re.fullmatch(
            r"T\d+", texto(seleccion["tratamiento_original"].value).upper()
        ):
            continue
        auditoria.append({
            **fila, "valores_originales_json": json.dumps(
                {c.coordinate: c.value for c in celdas if c.value is not None},
                default=representar, ensure_ascii=False,
            ),
        })
        for campo, celda in seleccion.items():
            if celda.data_type == "f":
                formulas.append({
                    **fila, "campo": campo, "celda": celda.coordinate,
                    "formula": celda.value, "valor_cache": cache[celda.coordinate].value,
                    "accion": "reconstruido_desde_campos" if campo == "codigo_excel" else "pendiente_de_verificacion",
                })
            fila[campo] = celda.value
        filas.append(fila)
    if columnas is None:
        raise ValueError(f"No se encontró un encabezado de datos en {hoja.title}")
    return filas, auditoria, formulas


def importar_catalogo(hoja, archivo, incidencias, es_factorial):
    catalogo = []
    if es_factorial:
        pares = ((1, 0, "biol"), (2, 3, "concentracion"), (4, 5, "combinacion"))
    else:
        # Formato original sin encabezados.
        pares = ((0, 1, "tratamiento"), (3, 4, "concentracion"), (6, 7, "concentracion"))
    for fila in hoja.iter_rows(min_row=2 if es_factorial else 1, min_col=1, max_col=8):
        for indice_clave, indice_valor, clase in pares:
            clave, valor = fila[indice_clave], fila[indice_valor]
            if clave.value is None and valor.value is None:
                continue
            registro = {
                "archivo_origen": archivo, "hoja_origen": hoja.title, "fila_origen": clave.row,
                "clase": clase, "codigo": texto(clave.value).upper(),
                "valor": valor.value if valor.data_type != "f" else None,
                "codigo_original": clave.value, "valor_original": valor.value,
            }
            catalogo.append(registro)
            if valor.data_type == "f":
                incidencias.agregar("FORMULA_NO_VERIFICADA", "alta", f"Fórmula en {valor.coordinate}.",
                                   "Contrastar la dosis o el tipo de biol con el registro original.", registro)
    return catalogo


def aplicar_correcciones(ruta, archivo, fichas):
    if not ruta.is_file():
        return []
    indice = {
        (fila["archivo_origen"], fila["hoja_origen"], str(fila["fila_origen"])): (clase, fila)
        for clase, filas in fichas.items() for fila in filas
    }
    registro = [r for r in leer_csv(ruta, CORRECCION) if r["archivo"] == archivo]
    aplicadas = set()
    for cambio in registro:
        clave = tuple(cambio[x] for x in ("archivo", "hoja", "fila"))
        campo = cambio["campo"]
        clase, fila = indice.get(clave, (None, None))
        contexto = f"correcciones.csv: {clave}, {campo}"
        if clase is None or campo not in CORREGIBLES[clase] or (*clave, campo) in aplicadas:
            raise ValueError(f"{contexto}: fila/campo inexistente, restringido o repetido")
        if not all(texto(cambio[x]) for x in ("motivo", "responsable", "valor_corregido")) or not fecha_iso(cambio["fecha"]):
            raise ValueError(f"{contexto}: faltan motivo, responsable, fecha válida o valor corregido (use NA)")
        actual = fila.get(campo)
        equivalentes = {representar(actual)}
        if isinstance(actual, str):
            equivalentes.add(actual.strip())
        if cambio["valor_original"] not in equivalentes:
            raise ValueError(f"{contexto}: el valor original no coincide")
        fila[campo] = None if cambio["valor_corregido"] == "NA" else cambio["valor_corregido"]
        aplicadas.add((*clave, campo))
    return registro


def numero(valor, campo, fila, incidencias):
    valor_texto = texto(valor)
    if not valor_texto or valor_texto.upper() == "NA":
        return None
    if re.fullmatch(r"[+-]?(?:\d+(?:[.,]\d+)?|[.,]\d+)", valor_texto):
        resultado = float(valor_texto.replace(",", "."))
        if resultado >= 0 and resultado != float("inf"):
            if campo != "numero_hojas" or resultado.is_integer():
                return int(resultado) if resultado.is_integer() else resultado
    incidencias.agregar(
        "MEDIDA_INVALIDA", "alta", f"Valor de {campo} no interpretable o fuera de dominio.",
        "Verificar el valor original y documentar cualquier corrección.", fila,
    )
    return None


def normalizar_fila(fila, clase, config, incidencias):
    if fila.get("codigo_excel") and not texto(fila["codigo_excel"]).startswith("="):
        codigo_previo = texto(fila["codigo_excel"]).upper()
    else:
        codigo_previo = ""
    tratamiento_excel, dosis, repeticion, planta = (texto(fila.get(k)).upper() for k in CLAVES)
    codigo_biol = tratamiento_excel
    tratamiento = tratamiento_excel
    if "codigo_biol_original" in fila:
        codigo_biol = texto(fila["codigo_biol_original"]).upper()
        tratamiento = config["codigos_biol_excel"].get(codigo_biol, "")
    if repeticion.isdecimal():
        repeticion = f"R{repeticion}"
    id_ue = f"{tratamiento}{dosis}{repeticion}" if (
        re.fullmatch(r"T\d+", tratamiento) and re.fullmatch(r"C\d+", dosis)
        and re.fullmatch(r"R\d+", repeticion)
    ) else None
    id_planta = planta if re.fullmatch(r"P[1-9]\d*", planta) else None
    fila.update(id_planta=id_planta, id_ue=id_ue, tratamiento=tratamiento,
                concentracion_codigo=dosis, repeticion=repeticion)
    if id_ue is None or id_planta is None:
        incidencias.agregar("IDENTIDAD_INVALIDA", "alta", "Identificación incompleta o inválida.",
                           "Revisar los cuatro campos de identificación en la ficha.", fila)
    compuesto = f"{codigo_biol}{dosis}{repeticion}{id_planta}" if id_ue and id_planta else None
    if codigo_previo and compuesto and compuesto != codigo_previo:
        incidencias.agregar("CODIGO_COMPUESTO", "alta", "El código escrito difiere de sus campos.",
                           "Contrastar el código escrito con el registro de la unidad.", fila)
    fila["codigo_excel"] = compuesto
    if clase == "germinacion":
        original = normalizar(fila.get("germinacion_original"))
        fila["germinada"] = {"si": True, "no": False}.get(original)
        if fila["germinada"] is None:
            incidencias.agregar("GERMINACION_SIN_ESTADO_VALIDO", "media",
                               f"{id_planta}: germinación ausente o distinta de sí/no.",
                               "Revisar la anotación de germinación de la planta.", fila)
        return

    es_crecimiento = clase == "crecimiento"
    campo_fecha = "fecha" if es_crecimiento else "fecha_cosecha"
    valor = fila.get(campo_fecha)
    if not es_crecimiento and not valor:
        valor = config["fecha_cosecha_confirmada"]
    fecha = fecha_iso(valor)
    if valor is not None and fecha is None:
        incidencias.agregar("FECHA_INVALIDA", "alta", f"Fecha inválida en {campo_fecha}.",
                           "Confirmar la fecha de medición o cosecha.", fila)
    fila[campo_fecha] = fecha
    medidas = MEDIDAS_CRECIMIENTO if es_crecimiento else MEDIDAS_COSECHA
    for campo in medidas:
        if campo in fila:
            fila[campo] = numero(fila[campo], campo, fila, incidencias)
    if es_crecimiento:
        faltantes = sum(fila[campo] is None for campo in medidas)
        fila.update(evaluacion=config["evaluaciones"].get(fecha), dds=dds(fecha, config["fecha_siembra"]),
                    estado_registro=("registrado", "parcial", "sin_medicion")[faltantes],
                    motivo="Medición ausente o pendiente de revisión" if faltantes else None)
    else:
        sin_germinar = normalizar(fila.get("observaciones")) in {"no germino", "no germinada"}
        fila["estado_planta"] = "no_germinada_reportada" if sin_germinar else "sin_estado_explicito"
        fila["motivo"] = fila.get("observaciones") if sin_germinar else None


def importar(config, archivo, contenido, raw, destino, incidencias):
    fichas = {"crecimiento": [], "cosecha": []}
    catalogo, auditoria, formulas, correcciones = [], [], [], []
    if contenido is not None:
        libro = load_workbook(BytesIO(contenido))
        cache = load_workbook(BytesIO(contenido), data_only=True)
        try:
            hojas = config["hojas"]
            if hojas["catalogo"] not in libro:
                raise ValueError(f"Falta la hoja {hojas['catalogo']} en {archivo}")
            hoja_catalogo = libro[hojas["catalogo"]]
            es_factorial = normalizar(hoja_catalogo["E1"].value) == "tratamientos axb"
            hoja_cosecha = hojas["cosecha_revisada"] if hojas["cosecha_revisada"] in libro else hojas["cosecha"]
            planes = [
                ("crecimiento", hojas["crecimiento"], CRECIMIENTO, (*MEDIDAS_CRECIMIENTO, "fecha")),
                ("cosecha", hoja_cosecha, COSECHA, ("diametro_raiz_mm", "longitud_raiz_mm")),
            ]
            if es_factorial or hojas["germinacion"] in libro:
                planes.insert(0, ("germinacion", hojas["germinacion"], GERMINACION, ("germinacion_original",)))
            if faltan := {hoja for _, hoja, _, _ in planes} - set(libro.sheetnames):
                raise ValueError(f"Faltan hojas en {archivo}: {sorted(faltan)}")
            catalogo = importar_catalogo(hoja_catalogo, archivo, incidencias, es_factorial)
            for clase, hoja, aliases, obligatorios in planes:
                if es_factorial:
                    obligatorios = (*obligatorios, "codigo_biol_original")
                registros, originales, expresiones = columnas_de_ficha(
                    libro[hoja], cache[hoja], archivo, aliases, obligatorios
                )
                fichas[clase] = registros
                auditoria.extend(originales)
                formulas.extend(expresiones)
            correcciones = aplicar_correcciones(raw / "correcciones.csv", archivo, fichas)
        finally:
            libro.close()
            cache.close()
    else:
        incidencias.agregar("ARCHIVO_AUSENTE", "alta", f"No se encontró {archivo}.",
                           "Incorporar el Excel de evaluaciones revisado en data/input.", {"archivo_origen": archivo})
        aplicar_correcciones(raw / "correcciones.csv", archivo, fichas)

    claves_corregidas = {
        (r["hoja"], int(r["fila"]), r["campo"]) for r in correcciones
    }
    for formula in formulas:
        clave = (formula["hoja_origen"], formula["fila_origen"], formula["campo"])
        if clave in claves_corregidas:
            formula["accion"] = "correccion_autorizada"
        elif formula["accion"] == "pendiente_de_verificacion":
            incidencias.agregar(
                "FORMULA_NO_VERIFICADA", "alta", f"{formula['celda']}: fórmula en {formula['campo']}.",
                "Validar el cálculo en el Excel o registrar una corrección autorizada.", formula,
            )

    bases = {}
    for base, fuente in (
        ("01_residuos", "residuos_informe"),
        ("02_elaboracion_biol", "elaboracion_informe"),
        ("03_composicion_biol", "composicion_certificados_inia"),
    ):
        bases[base] = leer_csv(RAIZ / "config" / f"{fuente}.csv", ESQUEMAS[base])
        escribir_csv(destino / f"{base}.csv", ESQUEMAS[base], bases[base])
    for clase, filas in fichas.items():
        for fila in filas:
            normalizar_fila(fila, clase, config, incidencias)
        escribir_csv(destino / f"{clase}_importado.csv", INTERIM[clase], filas)
    if "germinacion" not in fichas:
        (destino / "germinacion_importado.csv").unlink(missing_ok=True)
    escribir_csv(destino / "catalogo_excel.csv", f"{FUENTE} clase codigo valor codigo_original valor_original", catalogo)
    escribir_csv(destino / "registros_originales.csv", f"{FUENTE} valores_originales_json", auditoria)
    escribir_csv(destino / "formulas_excel.csv", f"{FUENTE} campo celda formula valor_cache accion", formulas)
    escribir_csv(destino / "correcciones_aplicadas.csv", CORRECCION, correcciones)
    return fichas, catalogo, bases
