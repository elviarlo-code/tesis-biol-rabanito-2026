"""Ejecuta la importación, validación y caracterización descriptiva."""

import argparse
import json
import re
from datetime import datetime
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from zoneinfo import ZoneInfo

from scripts.comun import RAIZ, Incidencias, configuracion

importar = import_module("scripts.01_importar_datos").importar
validar = import_module("scripts.02_validar_datos").validar


def seleccionar_excel(entrada, version):
    if not re.fullmatch(r"[0-9]{2}", version):
        raise ValueError("La versión debe tener dos dígitos, por ejemplo 01, 02 o 03.")
    return entrada / f"bases_de_datos_{version}.xlsx"


def ejecutar(entrada, destino, hasta="caracterizacion", config=None, *, version=None, raw=None):
    if config is None:
        config = configuracion()
    version_elegida = config["version_excel_predeterminada"] if version is None else version
    ruta = seleccionar_excel(entrada, version_elegida)
    fecha_procesamiento = datetime.now(ZoneInfo("America/Lima")).date().isoformat()
    try:
        contenido = ruta.read_bytes()
    except FileNotFoundError:
        if version is not None:
            raise FileNotFoundError(f"El Excel seleccionado no existe: {ruta}") from None
        contenido = None

    if raw is None:
        raw = entrada
    incidencias = Incidencias()
    fichas, catalogo, bases = importar(config, ruta.name, contenido, raw, destino / "data/interim", incidencias)
    reportes = destino / "outputs/reports"
    if hasta != "importacion":
        bases = validar(
            config, ruta.name if contenido is not None else None, raw, destino / "data/processed", reportes,
            fichas, catalogo, bases, incidencias,
        )
    if hasta == "caracterizacion":
        caracterizar = import_module("scripts.03_caracterizar_biol").caracterizar
        caracterizar(bases, destino / "outputs/tables", destino / "outputs/figures")

    procedencia = {
        "archivo": ruta.name,
        "version": version_elegida,
        "sha256": sha256(contenido).hexdigest() if contenido is not None else None,
        "fecha_procesamiento": fecha_procesamiento,
        "zona_horaria": "America/Lima",
        "estado": "procesado" if contenido is not None else "ausente",
    }
    reportes.mkdir(parents=True, exist_ok=True)
    (reportes / "procedencia_excel.json").write_text(
        json.dumps(procedencia, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return bases, incidencias.filas


def main():
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument("--version", metavar="NN", help="Versión del Excel, por ejemplo 01, 02 o 03.")
    argumentos.add_argument("--entrada", type=Path, default=RAIZ / "data/input",
                            help="Directorio de los Excel versionados.")
    argumentos.add_argument("--raw", type=Path, default=RAIZ / "data/raw",
                            help="Directorio local para correcciones y aplicaciones confirmadas.")
    argumentos.add_argument("--destino", type=Path, help="Directorio raíz para los productos generados.")
    argumentos.add_argument("--hasta", choices=("importacion", "validacion", "caracterizacion"),
                            default="caracterizacion", help="Última etapa que se ejecutará.")
    opciones = argumentos.parse_args()
    config = configuracion()
    version_elegida = config["version_excel_predeterminada"] if opciones.version is None else opciones.version
    try:
        ruta = seleccionar_excel(opciones.entrada, version_elegida)
        tiene_excel = ruta.is_file()
        destino = opciones.destino or (RAIZ if tiene_excel else RAIZ / "work/sin_excel")
        _, incidencias = ejecutar(
            opciones.entrada, destino, opciones.hasta, config, version=opciones.version, raw=opciones.raw,
        )
    except (FileNotFoundError, ValueError) as error:
        argumentos.error(str(error))
    if not tiene_excel:
        print(f"Excel ausente. Se generaron los productos disponibles en {destino}.")
    print(f"Versión {version_elegida}: {opciones.hasta} completada con {len(incidencias)} incidencias u observaciones.")
    print(f"Productos en {destino}")


if __name__ == "__main__":
    main()
