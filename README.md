# Evaluación del biol elaborado a partir de residuos de frutas sobre el comportamiento del cultivo de rabanito en Lambayeque 2026

Tesis de César Gabriel Zeña Ramos, Escuela Profesional de Ingeniería Ambiental, Universidad César Vallejo. El estudio evalúa bioles de piña, plátano y papaya en el cultivo de rabanito en Lambayeque, 2026.

La Fase 01 incluye importación de fichas, validación de registros y caracterización descriptiva de tres lotes. La [bitácora metodológica](docs/decisiones_metodologicas.md) recoge los hallazgos y las confirmaciones pendientes.

## Reproducir la Fase 01

Usar Python 3.12. Las versiones verificadas con Python 3.12.14 están fijadas en [requirements.txt](requirements.txt).

1. Colocar el Excel original `bases de datos_01.xlsx` en `data/raw/`. Para consultar la fuente documental, guardar allí también `Proyecto de Investigación final (1).docx` e `Informe de tesis CESAR ZEÑA (1).docx`. Esta carpeta es local y está excluida de Git.
2. Ejecutar desde la raíz del repositorio.

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   python run_pipeline.py
   python -m pytest -q
   ```

El Excel aporta los registros de campo. Los tres CSV en [config/](config/) son transcripciones cotejadas del informe y los certificados del INIA. Cuando falta el Excel, el comando genera los productos disponibles, las bases de campo vacías y una incidencia de archivo ausente en `work/sin_excel/`. También se puede indicar otra ubicación con `--entrada` y `--destino`, o ejecutar hasta una etapa con `--hasta importacion` o `--hasta validacion`.

## Productos

| Ubicación | Contenido |
|---|---|
| [Configuración](config/experimento.json) | Diseño provisional, fechas, dosis y horizonte del calendario. |
| `data/interim/` | Fichas importadas, catálogo, copia de valores y fórmulas por coordenada y bitácora de correcciones. Se genera localmente. |
| [Bases normalizadas](data/processed/) | Ocho CSV con residuos, elaboración, química, unidades, plantas, crecimiento, cosecha y aplicaciones. Los faltantes se escriben como `NA`. |
| [Reportes](outputs/reports/) | Libro Excel y cuatro CSV de incidencias, duplicados, pendientes y disponibilidad. |
| [Tablas](outputs/tables/) y [figuras](outputs/figures/) | Caracterización de los residuos, materiales, volumen, química e indicadores descriptivos. |
| [Plantillas](data/templates/) | Correcciones autorizadas, confirmación de aplicaciones, registro complementario de cosecha y residuos. |

La base normalizada de crecimiento conserva la procedencia y un estado para el seguimiento de cada fila. Cuando una clave planta–fecha se repite, todas sus filas quedan en revisión y se conservan en la importación local hasta resolver su validez. El reporte separa las coincidencias que requieren inspección de las claves repetidas.

## Registrar una revisión

Copiar la plantilla [correcciones.csv](data/templates/correcciones.csv) a `data/raw/` cuando el investigador autorice cambios. Registrar el nombre del Excel, la hoja exacta, la fila física, el campo canónico, el valor original, el valor corregido, el motivo, el responsable y la fecha. Consultar los nombres de campo en el [diccionario](docs/diccionario_variables.md). Usar `NA` para celdas sin valor. El programa comprueba el original, rechaza correcciones repetidas y escribe la bitácora local en `data/interim/correcciones_aplicadas.csv`.

Para confirmar aplicaciones, copiar [aplicaciones_confirmadas.csv](data/templates/aplicaciones_confirmadas.csv) a `data/raw/` y registrar cada unidad y fecha con una referencia breve a la evidencia. El proceso conserva la distinción entre eventos programados y confirmados. Las plantillas de cosecha y residuos sirven para sistematizar información adicional. El importador de campo lee el Excel y el archivo de correcciones.

Consultar el [diseño experimental](docs/diseno_experimental.md) y el [plan de análisis para fases posteriores](docs/plan_estadistico.md).
