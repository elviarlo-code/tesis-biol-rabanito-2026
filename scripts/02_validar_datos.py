"""Valida el diseño y publica bases normalizadas con un registro de incidencias."""

import re
from collections import Counter, defaultdict
from datetime import date, timedelta
from io import BytesIO
from itertools import combinations, product
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from scripts.comun import (
    APLICACION, ESQUEMAS, INCIDENCIA, MEDIDAS_COSECHA, MEDIDAS_CRECIMIENTO,
    dds, escribir_csv, fecha_iso, leer_csv, normalizar,
)

DUPLICADOS = {"CLAVE_DUPLICADA", "SERIE_COINCIDENTE", "BLOQUE_COINCIDENTE"}
DISPONIBILIDAD = "base tratamiento evaluacion variable filas observados faltantes combinaciones_teoricas combinaciones_sin_fila"
ACCION = "Contrastar las fichas originales con el investigador y registrar cualquier corrección."


def diseno(config):
    tratamientos = config["tipos_biol"]
    dosis = config["dosis_ml_l"]
    unidades = {}
    combinaciones = [("T0", "C0"), *product(
        (t for t in tratamientos if t != "T0"), (c for c in dosis if c != "C0")
    )]
    for t, c in combinaciones:
        repeticiones = config["repeticiones_testigo" if t == "T0" else "repeticiones_factorial"]
        for r in range(1, repeticiones + 1):
            clave = f"{t}{c}R{r}"
            unidades[clave] = {
                "id_ue": clave, "tratamiento": f"{t}{c}", "tipo_biol": tratamientos[t],
                "concentracion_codigo": c, "dosis_ml_l": dosis[c], "repeticion": f"R{r}",
                "id_lote": None if t == "T0" else f"BIO-{t}", "es_testigo": t == "T0",
            }
    return unidades


def validar_catalogo(catalogo, config, incidencias):
    vistos = set()
    for fila in catalogo:
        codigo, clase, valor = (fila[x] for x in ("codigo", "clase", "valor"))
        clave = (clase, codigo)
        if clave in vistos:
            incidencias.agregar("CATALOGO_DUPLICADO", "alta", f"Código {codigo} repetido en el catálogo.", ACCION, fila)
        vistos.add(clave)
        if clase == "tratamiento":
            esperado = config["tipos_biol"].get(codigo)
            coincide = esperado is not None and normalizar(esperado) == normalizar(valor)
        else:
            esperado = config["dosis_ml_l"].get(codigo)
            coincide = esperado is not None and str(esperado) == str(valor)
        if not coincide:
            incidencias.agregar("CATALOGO_INCOMPATIBLE", "alta",
                               f"{codigo}: valor en Excel {valor!s}, esperado {esperado!s}.", ACCION, fila)
    esperados = {
        *(("tratamiento", t) for t in config["tipos_biol"] if t != "T0"),
        *(("concentracion", c) for c in config["dosis_ml_l"]),
    }
    for clase, codigo in sorted(esperados - vistos):
        incidencias.agregar("CATALOGO_INCOMPLETO", "alta", f"Falta {codigo} ({clase}) en el catálogo.", ACCION,
                            {"archivo_origen": config["archivo_excel"], "hoja_origen": config["hojas"]["catalogo"]})


def validar_filas(filas, clase, config, unidades, incidencias):
    agrupadas = defaultdict(list)
    for fila in filas:
        planta, unidad = fila["id_planta"], fila["id_ue"]
        esperado = unidades.get(unidad)
        if esperado is None:
            incidencias.agregar("UNIDAD_FUERA_DISENO", "alta",
                               f"{planta}: combinación de tratamiento, dosis o repetición fuera del diseño.", ACCION, fila)
        planta_en_rango = planta is not None and int(planta[1:]) <= config["plantas_esperadas"]
        if planta and not planta_en_rango:
            incidencias.agregar("PLANTA_FUERA_DISENO", "alta", f"{planta} excede el rango de plantas.", ACCION, fila)
        if clase == "crecimiento":
            if esperado and fila.get("tipo_biol_original") and (
                normalizar(fila["tipo_biol_original"]) != normalizar(esperado["tipo_biol"])
            ):
                incidencias.agregar(
                    "ETIQUETA_BIOL", "alta",
                    f"{planta}: tipo de biol «{fila['tipo_biol_original']}» incompatible con {unidad}.", ACCION, fila,
                )
            validar_crecimiento(fila, config, incidencias)
            clave = (planta, fila["fecha"])
        else:
            validar_cosecha(fila, incidencias)
            clave = (planta,)
        if all(clave):
            agrupadas[clave].append((fila, esperado is not None and planta_en_rango))
    publicables = []
    for clave, grupo in agrupadas.items():
        if len(grupo) > 1:
            for fila, _ in grupo:
                incidencias.agregar("CLAVE_DUPLICADA", "alta", f"Clave duplicada {clave}. Todas sus filas quedan en revisión.",
                                   "Determinar la fila válida mediante la fuente o una corrección autorizada.", fila)
        elif grupo[0][1]:
            publicables.append(grupo[0][0])
    return publicables


def validar_crecimiento(fila, config, incidencias):
    planta, fecha = fila["id_planta"], fila["fecha"]
    if not fila["evaluacion"]:
        incidencias.agregar("FECHA_FUERA_CALENDARIO", "alta", f"{planta}: fecha ausente o fuera del calendario ({fecha}).",
                           ACCION, fila)
    if fecha and fecha > config["fecha_cosecha_informada"]:
        incidencias.agregar("POSTERIOR_COSECHA_INFORMADA", "media", f"{planta}: evaluación del {fecha}.",
                           "Validar la fecha informada de cosecha sin sustituirla automáticamente.", fila)
    if fecha and config["fecha_cosecha_confirmada"] and fecha > config["fecha_cosecha_confirmada"]:
        incidencias.agregar("POSTERIOR_COSECHA_CONFIRMADA", "alta", f"{planta}: evaluación del {fecha}.", ACCION, fila)
    if fila["altura_mm"] == 0 and (fila["numero_hojas"] or 0) > 0:
        incidencias.agregar("ALTURA_CERO_CON_HOJAS", "alta", f"{planta}: altura cero con hojas positivas.", ACCION, fila)
    faltan = [c for c in MEDIDAS_CRECIMIENTO if fila[c] is None]
    if faltan:
        incidencias.agregar("MEDICION_FALTANTE", "media", f"{planta}: faltan {', '.join(faltan)}.", ACCION, fila)


def validar_cosecha(fila, incidencias):
    faltan = [c for c in MEDIDAS_COSECHA if fila[c] is None]
    if faltan:
        incidencias.agregar("MEDICION_FALTANTE", "media", f"{fila['id_planta']}: faltan {', '.join(faltan)}.",
                           "Recuperar los datos disponibles y registrar el motivo de la ausencia.", fila)


def validar_cruces(fichas, incidencias):
    por_planta = defaultdict(list)
    for clase, filas in fichas.items():
        for fila in filas:
            if fila["id_planta"]:
                por_planta[fila["id_planta"]].append((clase, fila))
    plantas = []
    for planta, registros in sorted(por_planta.items(), key=lambda par: int(par[0][1:])):
        unidades = {fila["id_ue"] for _, fila in registros if fila["id_ue"]}
        cosechas = [fila for clase, fila in registros if clase == "cosecha"]
        clases = {clase for clase, _ in registros}
        base = registros[0][1]
        unidad = next(iter(unidades)) if len(unidades) == 1 else None
        no_germinadas = [fila for fila in cosechas if fila["estado_planta"] == "no_germinada_reportada"]
        crecimientos = [fila for clase, fila in registros if clase == "crecimiento"]
        medidas_crecimiento = [fila[c] for fila in crecimientos for c in MEDIDAS_CRECIMIENTO if fila[c] is not None]
        for fila in cosechas:
            if medidas_crecimiento and not any(medidas_crecimiento) and any(fila[c] for c in MEDIDAS_COSECHA):
                incidencias.agregar(
                    "COSECHA_CON_CRECIMIENTO_CERO", "alta",
                    f"{planta}: solo hay ceros en las mediciones de crecimiento y hay valores positivos de cosecha.",
                    "Confirmar si los ceros representan mediciones o un código de ausencia.", fila,
                )
            fecha_cosecha = fila["fecha_cosecha"]
            if fecha_cosecha:
                for medicion in crecimientos:
                    if medicion["fecha"] and medicion["fecha"] > fecha_cosecha:
                        incidencias.agregar(
                            "POSTERIOR_COSECHA_EN_FICHA", "alta",
                            f"{planta}: evaluación del {medicion['fecha']} posterior a su fecha de cosecha {fecha_cosecha}.",
                            ACCION, medicion,
                        )
        if len(unidades) > 1:
            fuentes = {(r["hoja_origen"], r["id_ue"]): r for _, r in registros}
            for fuente in fuentes.values():
                incidencias.agregar("ASIGNACION_PLANTA", "alta",
                                   f"{planta}: varias unidades o repeticiones ({', '.join(sorted(unidades))}).", ACCION, fuente)
        if len(clases) == 1:
            incidencias.agregar("PLANTA_EN_UNA_FICHA", "media", f"{planta}: solo figura en {next(iter(clases))}.", ACCION, base)
        if no_germinadas:
            for clase, fila in registros:
                medidas = MEDIDAS_CRECIMIENTO if clase == "crecimiento" else MEDIDAS_COSECHA
                if any(fila[c] is not None for c in medidas):
                    es_cero = all(fila[c] == 0 for c in medidas)
                    incidencias.agregar("NO_GERMINADA_CON_REGISTRO", "media" if es_cero else "alta",
                                       f"{planta}: ficha indica que no germinó y hay valores "
                                       f"{'registrados como cero' if es_cero else 'agronómicos'} en {clase}.",
                                       ACCION, fila)
        plantas.append({
            "id_planta": planta, "id_ue": unidad, "codigo_original": base["codigo_original"],
            "germinada": False if no_germinadas else None,
            "estado_planta": "no_germinada_reportada" if no_germinadas else "sin_estado_explicito",
            "motivo": no_germinadas[0]["motivo"] if no_germinadas else None,
            "observaciones": "Asignación de unidad pendiente" if unidad is None else None,
        })
    return plantas


def revisar_bloques(filas, config, incidencias):
    por_planta = defaultdict(list)
    por_tratamiento = defaultdict(list)
    for fila in filas:
        por_planta[fila["id_planta"]].append(fila)
        por_tratamiento[(fila["tratamiento"], fila["concentracion_codigo"])].append(fila)

    def firma(datos):
        return tuple((r["fecha"], *(r[c] for c in MEDIDAS_CRECIMIENTO)) for r in datos)

    def revisar(grupos, codigo, minimo):
        firmas = defaultdict(list)
        for clave, datos in grupos.items():
            secuencia = firma(datos)
            if sum(any(x not in (None, 0) for x in r[1:]) for r in secuencia) >= minimo:
                firmas[secuencia].append((clave, datos[0], datos[-1]))
        for equivalentes in firmas.values():
            if len(equivalentes) > 1:
                for clave, inicio, fin in equivalentes:
                    incidencias.agregar(codigo, "alta",
                        f"Valores y fechas coincidentes para {clave}, filas {inicio['fila_origen']}–{fin['fila_origen']}. "
                        f"Coincidencias: {', '.join(str(k) for k, _, _ in equivalentes if k != clave)}.",
                        "Verificar una posible copia de mediciones; conservar los valores originales.", inicio)

    revisar(por_planta, "SERIE_COINCIDENTE", 2)
    revisar(por_tratamiento, "BLOQUE_COINCIDENTE", 3)

    rangos = config["rangos_preliminares_crecimiento"]
    ventanas = {
        (inicio, fin): [r for r in filas if inicio <= r["fila_origen"] <= fin]
        for inicio, fin in rangos
    }
    iguales = set()
    for (r1, v1), (r2, v2) in combinations(ventanas.items(), 2):
        if any(any(r[c] is not None for c in MEDIDAS_CRECIMIENTO) for r in v1) and firma(v1) == firma(v2):
            iguales.update((r1, r2))
            incidencias.agregar("BLOQUE_COINCIDENTE", "alta", f"Los rangos {r1} y {r2} coinciden.", ACCION, v1[0])
    for (inicio, fin), ventana in ventanas.items():
        if (inicio, fin) not in iguales:
            con_medicion = sum(any(r[c] is not None for c in MEDIDAS_CRECIMIENTO) for r in ventana)
            incidencias.agregar(
                "RANGO_PRELIMINAR_REVISADO", "informativa",
                f"Filas {inicio}–{fin}: {len(ventana)} filas de datos y {con_medicion} con mediciones. "
                "Sin coincidencia de mediciones con los otros rangos propuestos.",
                "Conservar el resultado de la comparación como referencia.",
                {"archivo_origen": config["archivo_excel"], "hoja_origen": config["hojas"]["crecimiento"], "fila_origen": inicio},
            )


def generar_aplicaciones(config, unidades, raw):
    inicio = date.fromisoformat(config["primera_aplicacion_biol"])
    fin = date.fromisoformat(config["horizonte_calendario_teorico"])
    if config["frecuencia_aplicacion"] != "semanal" or config["dia_aplicacion"] != "lunes" or inicio.weekday() != 0:
        raise ValueError("El calendario requiere una primera aplicación programada un lunes y frecuencia semanal.")
    if fin < inicio:
        raise ValueError("El horizonte teórico precede a la primera aplicación programada.")
    programadas = {}
    for delta in range(0, (fin - inicio).days + 1, 7):
        fecha = (inicio + timedelta(days=delta)).isoformat()
        for id_ue, unidad in unidades.items():
            if not unidad["es_testigo"]:
                programadas[(id_ue, fecha)] = {
                    "id_ue": id_ue, "fecha": fecha, "dosis_ml_l": unidad["dosis_ml_l"],
                    "estado_aplicacion": "programada", "observaciones": "Calendario teórico hasta la última evaluación.",
                }
    ruta = raw / "aplicaciones_confirmadas.csv"
    confirmadas = set()
    if ruta.is_file():
        for fila in leer_csv(ruta, APLICACION):
            fecha, id_ue = fecha_iso(fila["fecha"]), fila["id_ue"].strip().upper()
            clave = (id_ue, fecha)
            unidad = unidades.get(id_ue)
            dosis = fila["dosis_ml_l"].strip()
            if (not fecha or not unidad or unidad["es_testigo"] or clave in confirmadas
                    or not fila["evidencia"].strip() or fila["evidencia"].strip().upper() == "NA"
                    or dosis not in {"", "NA", str(unidad["dosis_ml_l"])}):
                raise ValueError(f"{ruta.name}: unidad, fecha, dosis o evidencia inválida o evento duplicado: {clave}")
            confirmadas.add(clave)
            programadas[clave] = {
                **fila, "id_ue": id_ue, "fecha": fecha, "dosis_ml_l": dosis or None,
                "estado_aplicacion": "confirmada",
                "observaciones": f"{fila['observaciones']} Evidencia: {fila['evidencia']}".strip(),
            }
    for (id_ue, fecha), fila in sorted(programadas.items()):
        yield {**fila, "id_aplicacion": f"{id_ue}-{fecha}", "dds": dds(fecha, config["fecha_siembra"])}


def disponibilidad(crecimiento, cosecha, config, unidades):
    tratamientos = Counter(u["tratamiento"] for u in unidades.values())
    n_plantas = config["plantas_por_ue"]
    for base, conjunto, medidas in (
        ("crecimiento", crecimiento, MEDIDAS_CRECIMIENTO), ("cosecha", cosecha, MEDIDAS_COSECHA),
    ):
        grupos = [(None, None, conjunto, config["plantas_esperadas"] *
                   (len(config["evaluaciones"]) if base == "crecimiento" else 1))]
        evaluaciones = [*config["evaluaciones"].values()] if base == "crecimiento" else [None]
        for tratamiento, evaluacion in product(tratamientos, evaluaciones):
            datos = [r for r in conjunto if r["id_ue"] in unidades
                     and unidades[r["id_ue"]]["tratamiento"] == tratamiento and r.get("evaluacion") == evaluacion]
            grupos.append((tratamiento, evaluacion, datos, tratamientos[tratamiento] * n_plantas))
        for tratamiento, evaluacion, datos, teoricas in grupos:
            claves_en_calendario = sum(base == "cosecha" or bool(r["evaluacion"]) for r in datos)
            for variable in medidas:
                n = sum(r[variable] is not None for r in datos)
                yield {
                    "base": base, "tratamiento": tratamiento, "evaluacion": evaluacion, "variable": variable,
                    "filas": len(datos), "observados": n, "faltantes": len(datos) - n,
                    "combinaciones_teoricas": teoricas, "combinaciones_sin_fila": max(0, teoricas - claves_en_calendario),
                }


def escribir_reportes(ruta, incidencias, resumen):
    filas = incidencias.filas
    productos = (
        ("inconsistencias", INCIDENCIA, filas),
        ("registros_duplicados", INCIDENCIA, [r for r in filas if r["codigo"] in DUPLICADOS]),
        ("registros_pendientes_revision", INCIDENCIA, [r for r in filas if r["gravedad"] in {"alta", "media"}]),
        ("resumen_disponibilidad", DISPONIBILIDAD, resumen),
    )
    libro = Workbook()
    libro.remove(libro.active)
    for nombre, campos, datos in productos:
        escribir_csv(ruta / f"{nombre}.csv", campos, datos)
        hoja = libro.create_sheet(nombre)
        hoja.append(campos.split())
        for fila in datos:
            hoja.append([fila.get(c) for c in campos.split()])
            for celda in hoja[hoja.max_row]:
                if celda.data_type == "f":
                    celda.data_type = "s"
        hoja.freeze_panes = "A2"
        hoja.auto_filter.ref = hoja.dimensions
        for celda in hoja[1]:
            celda.font = Font(bold=True)
            hoja.column_dimensions[get_column_letter(celda.column)].width = (
                65 if celda.value in {"descripcion", "accion_recomendada"} else max(17, len(celda.value) + 2)
            )
    guardar_excel(libro, ruta / "reporte_validacion.xlsx")


def guardar_excel(libro, ruta):
    # Se estabilizan los metadatos automáticos del XLSX para ejecuciones reproducibles.
    buffer = BytesIO()
    libro.save(buffer)
    with NamedTemporaryFile(dir=ruta.parent, delete=False) as archivo:
        temporal = Path(archivo.name)
        try:
            with ZipFile(buffer) as original, ZipFile(archivo, "w", ZIP_DEFLATED) as copia:
                for nombre in original.namelist():
                    contenido = original.read(nombre)
                    if nombre == "docProps/core.xml":
                        contenido = re.sub(
                            rb"(<dcterms:(created|modified)[^>]*>)[^<]+",
                            rb"\g<1>2000-01-01T00:00:00Z", contenido,
                        )
                    copia.writestr(ZipInfo(nombre), contenido, compress_type=ZIP_DEFLATED)
            archivo.close()
            temporal.replace(ruta)
        finally:
            temporal.unlink(missing_ok=True)


def validar(config, raw, destino, reportes, fichas, catalogo, bases, incidencias):
    unidades_teoricas = diseno(config)
    tiene_excel = (raw / config["archivo_excel"]).is_file()
    if tiene_excel:
        validar_catalogo(catalogo, config, incidencias)
    crecimiento = validar_filas(fichas["crecimiento"], "crecimiento", config, unidades_teoricas, incidencias)
    cosecha = validar_filas(fichas["cosecha"], "cosecha", config, unidades_teoricas, incidencias)
    plantas = validar_cruces(fichas, incidencias)
    por_ue = Counter(p["id_ue"] for p in plantas)
    fuentes = {r["id_ue"]: r for filas in fichas.values() for r in filas if r["id_ue"]}
    unidades = []
    if tiene_excel:
        revisar_bloques(fichas["crecimiento"], config, incidencias)
        for id_ue, unidad in unidades_teoricas.items():
            cantidad = por_ue[id_ue]
            fuente = fuentes.get(id_ue)
            if cantidad != config["plantas_por_ue"]:
                incidencias.agregar("PLANTAS_POR_UNIDAD", "alta", f"{id_ue}: {cantidad} plantas asignadas.", ACCION, fuente)
            if fuente:
                unidades.append({**unidad, "numero_plantas": cantidad, "observaciones": "Correspondencia física por confirmar."})
        conteo = Counter(u["tratamiento"] for u in unidades)
        for tratamiento in dict.fromkeys(u["tratamiento"] for u in unidades_teoricas.values()):
            n = conteo[tratamiento]
            if n != config["repeticiones_factorial"]:
                incidencias.agregar(
                    "REPETICIONES_DESIGUALES", "media" if tratamiento == "T0C0" else "alta",
                    f"{tratamiento}: {n} unidad(es) registrada(s).",
                    "Confirmar el número de unidades independientes y revisar la comparación con el testigo.",
                    next((fuente for id_ue, fuente in fuentes.items() if id_ue.startswith(tratamiento)),
                         {"archivo_origen": config["archivo_excel"]}),
                )
        esperadas = {f"P{i}" for i in range(1, config["plantas_esperadas"] + 1)}
        for planta in sorted(esperadas - {p["id_planta"] for p in plantas}, key=lambda p: int(p[1:])):
            incidencias.agregar("PLANTA_AUSENTE", "alta", f"{planta}: ausente de ambas fichas.", ACCION,
                               {"archivo_origen": config["archivo_excel"]})
        presentes = {(r["id_planta"], r["fecha"]) for r in crecimiento}
        for planta, fecha in product((p["id_planta"] for p in plantas), config["evaluaciones"]):
            if (planta, fecha) not in presentes:
                incidencias.agregar("COMBINACION_SIN_FILA_PUBLICABLE", "media",
                                   f"{planta} {fecha}: combinación sin fila publicable.", ACCION,
                                   {"archivo_origen": config["archivo_excel"], "hoja_origen": config["hojas"]["crecimiento"]})
        if config["fecha_cosecha_confirmada"] is None and any(not fila["fecha_cosecha"] for fila in cosecha):
            incidencias.agregar("FECHA_COSECHA_NO_CONFIRMADA", "alta", "Hay registros de cosecha sin fecha validada.",
                               "Verificar la fecha real por ficha o registrar la fecha global confirmada.",
                               {"archivo_origen": config["archivo_excel"], "hoja_origen": config["hojas"]["cosecha"]})

    filas_en_revision = {(r["hoja"], r["fila"]) for r in incidencias.filas if r["gravedad"] == "alta"}
    for fila in crecimiento:
        if (fila["hoja_origen"], fila["fila_origen"]) in filas_en_revision:
            fila["estado_registro"] = "pendiente_revision"
            fila["motivo"] = "Consultar el reporte de validación por hoja y fila."
    bases.update({
        "04_unidades_experimentales": unidades,
        "05_plantas": plantas,
        "06_crecimiento": crecimiento,
        "07_cosecha": cosecha,
        "08_aplicaciones_biol": list(generar_aplicaciones(config, unidades_teoricas, raw)),
    })
    for nombre, filas in bases.items():
        escribir_csv(destino / f"{nombre}.csv", ESQUEMAS[nombre], filas)
    escribir_reportes(reportes, incidencias, list(disponibilidad(crecimiento, cosecha, config, unidades_teoricas)))
    return bases
