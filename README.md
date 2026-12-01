# Evaluación del biol elaborado a partir de residuos de frutas sobre el comportamiento del cultivo de rabanito en Lambayeque 2026

Tesis de César Gabriel Zeña Ramos, Escuela Profesional de Ingeniería Ambiental, Universidad César Vallejo. El estudio evalúa bioles de piña, plátano y papaya en el cultivo de rabanito en Lambayeque, 2026.

La Fase 01 incluye importación de fichas, validación de registros y caracterización descriptiva de tres lotes. La versión 04 corrige los códigos de tratamiento del catálogo y omite la columna de diámetro del bulbo. Es la versión predeterminada. La [bitácora metodológica](docs/decisiones_metodologicas.md) recoge los hallazgos y las confirmaciones pendientes.

## Reproducir la Fase 01

Usar Python 3.12. Las versiones verificadas con Python 3.12.14 están fijadas en [requirements.txt](requirements.txt).

1. Usar `data/input/bases_de_datos_04.xlsx`. Las versiones 01 y 03 están disponibles para reproducir los resultados anteriores. Para agregar otra versión, usar un nombre de la forma `bases_de_datos_NN.xlsx`. Revisar las hojas, las anotaciones y los metadatos antes de versionar cada archivo para excluir datos personales sensibles. Guardar los originales de tesis, certificados y la copia original del Excel en `data/raw/`, excluida de Git.
2. Ejecutar desde la raíz del repositorio.

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   python run_pipeline.py --version 04
   python -m scripts.04_analisis_factorial
   python -m pytest -q
   ```

`--version NN` selecciona un Excel por su nombre exacto y exige que exista. El comando sin ese parámetro toma la versión predeterminada de [config/experimento.json](config/experimento.json). Si esa versión falta, genera las bases de campo vacías y una incidencia en `work/sin_excel/`. Para cambiar las ubicaciones se puede indicar `--entrada` (carpeta de Excel), `--raw` (revisión local) o `--destino` (productos). `--hasta importacion` y `--hasta validacion` limitan la ejecución a una etapa.

La versión 04 contiene germinación (`inst_001`), crecimiento longitudinal (`inst_002`) y morfología y rendimiento de cosecha (`inst _003_rev`), además del catálogo `datos`. La base de plantas conserva la germinación con su fila de origen. Los identificadores normalizados usan biol, concentración y repetición de las fichas. La base de unidades conserva también el código de tratamiento del Excel. La versión 04 concuerda con el catálogo en los diez códigos de tratamiento.

Los tres CSV en [config/](config/) son transcripciones cotejadas del informe y los certificados del INIA. La [procedencia del Excel](outputs/reports/procedencia_excel.json) registra el nombre, la versión, el SHA-256 de los bytes usados y la fecha de procesamiento en la zona horaria de Lima.

## Procesar en GitHub Actions

En **Actions**, abrir **Procesar datos experimentales**, pulsar **Run workflow**, elegir la rama y seleccionar la versión. El artefacto `datos-experimentales-vNN` reúne las bases, tablas, figuras, reportes y la procedencia. Para la versión 04 incluye la base de rendimiento por maceta. El workflow usa permisos de solo lectura. GitHub habilita el lanzamiento manual cuando el archivo del workflow está presente en la rama predeterminada.

## Productos

| Ubicación | Contenido |
|---|---|
| [Configuración](config/experimento.json) | Diseño provisional, fechas confirmadas, dosis y versión predeterminada. |
| [Excel versionados](data/input/) | Copias de evaluaciones agronómicas revisadas para publicación en el repositorio privado. |
| `data/interim/` | Fichas importadas, catálogo, copia de valores y fórmulas por coordenada y bitácora de correcciones. Se genera localmente. |
| [Bases normalizadas](data/processed/) | Ocho CSV con residuos, elaboración, química, unidades, plantas con germinación, crecimiento, cosecha y aplicaciones. Los faltantes se escriben como `NA`. |
| [Reportes](outputs/reports/) | Libro Excel, cuatro CSV de incidencias, duplicados, pendientes y disponibilidad, y manifiesto JSON de procedencia. |
| [Tablas](outputs/tables/) y [figuras](outputs/figures/) | Caracterización de los residuos, materiales, volumen, química e indicadores descriptivos. |
| [Preparación factorial](outputs/analisis/) | Rendimiento en gramos por maceta y manifiesto del análisis. |
| [Tablas factoriales](outputs/tables/factorial/) y [gráficos factoriales](outputs/figures/factorial/) | ANOVA, comparaciones de Tukey, medias por combinación y diagnóstico del modelo. |
| [Plantillas](data/templates/) | Correcciones autorizadas, confirmación de aplicaciones, registro complementario de cosecha y residuos. |

La base normalizada de crecimiento conserva la procedencia y un estado para el seguimiento de cada fila. Cuando una clave planta–fecha se repite, todas sus filas quedan en revisión y se conservan en la importación local hasta resolver su validez. El reporte separa las coincidencias que requieren inspección de las claves repetidas.

## Registrar una revisión

Copiar la plantilla [correcciones.csv](data/templates/correcciones.csv) a `data/raw/` cuando el investigador autorice cambios. Registrar el nombre del Excel, la hoja exacta, la fila física, el campo canónico, el valor original, el valor corregido, el motivo, el responsable y la fecha. Consultar los nombres de campo en el [diccionario](docs/diccionario_variables.md). Usar `NA` para celdas sin valor. El programa aplica las correcciones que indiquen el nombre exacto del Excel seleccionado, comprueba el original, rechaza correcciones repetidas y escribe la bitácora local en `data/interim/correcciones_aplicadas.csv`.

Para confirmar aplicaciones, copiar [aplicaciones_confirmadas.csv](data/templates/aplicaciones_confirmadas.csv) a `data/raw/` y registrar cada unidad y fecha con una referencia breve a la evidencia. El proceso conserva la distinción entre eventos programados y confirmados. Las plantillas de cosecha y residuos sirven para sistematizar información adicional. El importador de campo lee el Excel y el archivo de correcciones.

## Ejecutar ANOVA factorial y Tukey

El comando de preparación genera una fila por maceta con la suma de los pesos frescos de sus tres plantas. Las 27 macetas factoriales forman el arreglo biol × dosis, con tres repeticiones por combinación. La maceta testigo se conserva para descripción.

Después de procesar el Excel y revisar la preparación, ejecutar el análisis explícitamente.

```bash
python -m scripts.04_analisis_factorial --ejecutar
```

La ejecución genera [tablas](outputs/tables/factorial/), [gráficos](outputs/figures/factorial/) y un [resumen con la procedencia](outputs/reports/factorial/resumen.json). Los archivos versionados corresponden al Excel 04. El [plan estadístico](docs/plan_estadistico.md) documenta las comparaciones y sus supuestos.
