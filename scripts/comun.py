"""Esquemas, fechas y escritura de los productos de la Fase 01."""

import csv
import json
import os
import re
import tempfile
import unicodedata
from datetime import date, datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FUENTE = "archivo_origen hoja_origen fila_origen"
ESQUEMAS = {
    "01_residuos": "id_residuo tipo_fruta fecha_caracterizacion peso_kg estado_madurez color estado_fisico materia_extraña procedencia observaciones",
    "02_elaboracion_biol": "id_lote id_residuo tipo_biol peso_residuo_kg capacidad_biodigestor_l volumen_trabajo_reportado_l agua_l microorganismos_activados_l estiercol_kg melaza_kg leche_l chicha_jora_l alfalfa_kg ceniza_kg levadura_g duracion_fermentacion_dias volumen_biol_obtenido_l observaciones",
    "03_composicion_biol": "id_lote tipo_biol fecha_emision pagina_certificado ph ce_reportada unidad_ce_reportada materia_organica_pct n_pct p2o5_pct k2o_pct cao_pct mgo_pct materia_seca_pct humedad_pct cenizas_pct carbono_pct relacion_c_n porosidad_pct",
    "04_unidades_experimentales": "id_ue tratamiento tipo_biol concentracion_codigo dosis_ml_l repeticion id_lote es_testigo numero_plantas observaciones tratamiento_excel",
    "05_plantas": f"id_planta id_ue codigo_original germinada estado_planta motivo observaciones {FUENTE}",
    "06_crecimiento": f"id_planta id_ue fecha evaluacion dds altura_mm numero_hojas estado_registro motivo {FUENTE}",
    "07_cosecha": f"id_planta id_ue fecha_cosecha diametro_raiz_mm longitud_raiz_mm diametro_bulbo_mm peso_fresco_bulbo_g estado_planta motivo observaciones {FUENTE}",
    "08_aplicaciones_biol": "id_aplicacion id_ue fecha dds dosis_ml_l volumen_solucion_ml metodo_aplicacion estado_aplicacion observaciones",
}
INCIDENCIA = "id_incidencia codigo gravedad archivo hoja fila descripcion accion_recomendada"
CORRECCION = "archivo hoja fila campo valor_original valor_corregido motivo responsable fecha"
APLICACION = "id_ue fecha dosis_ml_l volumen_solucion_ml metodo_aplicacion evidencia observaciones"
MEDIDAS_CRECIMIENTO = ("altura_mm", "numero_hojas")
MEDIDAS_COSECHA = ("diametro_raiz_mm", "longitud_raiz_mm", "diametro_bulbo_mm", "peso_fresco_bulbo_g")


def configuracion():
    return json.loads((RAIZ / "config/experimento.json").read_text(encoding="utf-8"))


def leer_csv(ruta, columnas=None):
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo)
        if columnas and lector.fieldnames != columnas.split():
            raise ValueError(f"Encabezado inesperado en {ruta.name}: se requiere {columnas}")
        filas = list(lector)
        if any(None in fila or None in fila.values() for fila in filas):
            raise ValueError(f"Cantidad de campos incorrecta en {ruta.name}")
        return filas


def escribir_csv(ruta, columnas, filas):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    campos = columnas.split()
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="", dir=ruta.parent, delete=False
    ) as archivo:
        temporal = Path(archivo.name)
        try:
            escritor = csv.DictWriter(archivo, campos, lineterminator="\n")
            escritor.writeheader()
            for fila in filas:
                escritor.writerow({c: representar(fila.get(c)) for c in campos})
            archivo.close()
            os.replace(temporal, ruta)
        finally:
            temporal.unlink(missing_ok=True)


def representar(valor):
    if valor is None:
        return "NA"
    if isinstance(valor, bool):
        return str(valor).lower()
    if isinstance(valor, datetime):
        return valor.isoformat(sep=" ")
    return str(valor)


def texto(valor):
    return str(valor).strip() if valor is not None else ""


def normalizar(valor):
    sin_acentos = unicodedata.normalize("NFKD", texto(valor))
    letras = "".join(c for c in sin_acentos if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", letras.lower()).strip()


def fecha_iso(valor):
    if isinstance(valor, datetime):
        return valor.date().isoformat()
    if isinstance(valor, date):
        return valor.isoformat()
    valor = texto(valor)
    for formato in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(valor, formato).date().isoformat()
        except ValueError:
            continue
    return None


def dds(fecha, fecha_siembra):
    if fecha:
        return (date.fromisoformat(fecha) - date.fromisoformat(fecha_siembra)).days
    return None


class Incidencias:
    def __init__(self):
        self.filas = []

    def agregar(self, codigo, gravedad, descripcion, accion, fuente=None):
        fuente = fuente or {}
        self.filas.append({
            "id_incidencia": f"INC-{len(self.filas) + 1:04d}",
            "codigo": codigo, "gravedad": gravedad,
            "archivo": fuente.get("archivo_origen"),
            "hoja": fuente.get("hoja_origen"), "fila": fuente.get("fila_origen"),
            "descripcion": descripcion, "accion_recomendada": accion,
        })
