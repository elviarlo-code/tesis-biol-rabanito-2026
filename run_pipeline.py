"""Ejecuta la Fase 01 de importación, validación y caracterización descriptiva."""

import argparse
from importlib import import_module
from pathlib import Path

from scripts.comun import RAIZ, Incidencias, configuracion

importar = import_module("scripts.01_importar_datos").importar
validar = import_module("scripts.02_validar_datos").validar


def ejecutar(entrada, destino, hasta="caracterizacion", config=None):
    if config is None:
        config = configuracion()
    incidencias = Incidencias()
    fichas, catalogo, bases = importar(config, entrada, destino / "data/interim", incidencias)
    if hasta == "importacion":
        return bases, incidencias.filas
    bases = validar(
        config, entrada, destino / "data/processed", destino / "outputs/reports",
        fichas, catalogo, bases, incidencias,
    )
    if hasta == "caracterizacion":
        caracterizar = import_module("scripts.03_caracterizar_biol").caracterizar
        caracterizar(bases, destino / "outputs/tables", destino / "outputs/figures")
    return bases, incidencias.filas


def main():
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument("--entrada", type=Path, default=RAIZ / "data/raw",
                            help="Directorio con el Excel y los CSV de revisión opcionales.")
    argumentos.add_argument("--destino", type=Path, help="Directorio raíz para los productos generados.")
    argumentos.add_argument("--hasta", choices=("importacion", "validacion", "caracterizacion"),
                            default="caracterizacion", help="Última etapa que se ejecutará.")
    opciones = argumentos.parse_args()
    config = configuracion()
    tiene_excel = (opciones.entrada / config["archivo_excel"]).is_file()
    destino = opciones.destino or (RAIZ if tiene_excel else RAIZ / "work/sin_excel")
    if not tiene_excel:
        print(f"Excel ausente. Se generarán los productos disponibles en {destino}.")
    _, incidencias = ejecutar(opciones.entrada, destino, opciones.hasta, config)
    print(f"Fase 01: {opciones.hasta} completada con {len(incidencias)} incidencias u observaciones.")
    print(f"Productos en {destino}")


if __name__ == "__main__":
    main()
