# Evaluación del biol elaborado a partir de residuos de frutas sobre el comportamiento del cultivo de rabanito en Lambayeque 2026

Tesis de César Gabriel Zeña Ramos, Escuela Profesional de Ingeniería Ambiental, Universidad César Vallejo. El estudio evalúa bioles de piña, plátano y papaya en el cultivo de rabanito en Lambayeque, 2026.

## Empieza aquí

Este repositorio es el respaldo de los datos y del análisis del informe. Si recibiste el ZIP, descomprímelo y abre este README desde la carpeta principal. Las rutas llevan a los mismos archivos que están en GitHub. Puedes consultar los Excel, CSV y PNG sin instalar Python.

1. **Para revisar las mediciones de campo**, abre el [Excel 04](data/input/bases_de_datos_04.xlsx).
2. **Para revisar la composición de los bioles**, abre la [tabla química](outputs/tables/caracterizacion_quimica.csv) y los [gráficos descriptivos](outputs/figures/).
3. **Para revisar los resultados del informe**, abre la [tabla del ANOVA](outputs/tables/factorial/anova.csv), la [tabla de Tukey](outputs/tables/factorial/tukey.csv) y el [gráfico de Tukey por combinación](outputs/figures/factorial/tukey_combinaciones.png).
4. **Para repetir el análisis**, sigue las instrucciones de Python de este README. Si te piden trabajar en SPSS, usa el [CSV por maceta](outputs/analisis/rendimiento_por_maceta.csv) y las especificaciones de la sección de SPSS.

El Word y el PDF del informe se entregan por separado. El ZIP del repositorio reúne los archivos versionados que respaldan el trabajo.

## Qué se hizo para la tesis

1. **Se documentó el diseño.** Se evaluaron tres tipos de biol (piña, plátano y papaya) a tres dosis (50, 100 y 150 mL/L) con tres macetas independientes por combinación. Se incluyó una maceta testigo sin biol. La siembra se realizó el 5 de octubre de 2026 y la cosecha el 24 de noviembre, a los 50 días. El calendario distingue las aplicaciones programadas de las confirmadas. La aplicación del 23 de noviembre requiere confirmación específica. [Diseño experimental](docs/diseno_experimental.md)
2. **Se sistematizaron las fichas.** El Excel 04 reúne germinación, evaluaciones repetidas de altura y número de hojas, mediciones de cosecha y el catálogo de tratamientos. Corrige las seis discrepancias de códigos de la versión anterior y retira la columna de diámetro de bulbo. Las mediciones se organizaron en bases separadas con identificadores de maceta y planta. [Bases normalizadas](data/processed/) · [Diccionario de variables](docs/diccionario_variables.md)
3. **Se validaron los datos.** El procesamiento registra incidencias, claves duplicadas, filas pendientes y disponibilidad. También registra el nombre, la versión, el hash SHA-256 y la fecha de procesamiento del Excel. [Reporte de validación](outputs/reports/reporte_validacion.xlsx) · [Procedencia del Excel](outputs/reports/procedencia_excel.json) · [Bitácora metodológica](docs/decisiones_metodologicas.md)
4. **Se caracterizaron los bioles.** Se sistematizaron los materiales, los residuos, el volumen obtenido y los resultados de laboratorio, incluidos el pH, la conductividad eléctrica y los nutrientes reportados. Se elaboraron tablas y gráficos descriptivos de un lote por fruta. Con ese diseño, los resultados químicos describen los tres lotes ensayados. [Composición química](outputs/tables/caracterizacion_quimica.csv)
5. **Se analizó el rendimiento en cosecha.** Se calculó el peso fresco total por maceta y se ejecutaron el ANOVA factorial y Tukey. La germinación, la altura y el número de hojas están sistematizados para consultas y análisis posteriores. [Plan estadístico](docs/plan_estadistico.md)

## Estructura del repositorio

```text
tesis-biol-rabanito-2026/
├── .github/
│   └── workflows/         Pruebas y procesamiento manual en GitHub
├── config/                 Fechas, dosis, versión del Excel y datos de los bioles
├── data/
│   ├── input/              Excel agronómicos versionados 01, 03 y 04
│   ├── raw/                Documentos originales y registros locales de revisión
│   ├── interim/            Fichas importadas y archivos intermedios locales
│   ├── processed/          Ocho bases normalizadas en CSV
│   └── templates/          Plantillas para registros adicionales y correcciones
├── docs/                   Diseño, diccionario, decisiones y plan estadístico
├── outputs/
│   ├── analisis/           Rendimiento por maceta y registro de preparación
│   ├── tables/             Tablas descriptivas de bioles y del experimento
│   │   └── factorial/      ANOVA, Tukey, medias, supuestos y residuos del modelo
│   ├── figures/            Gráficos de pH, conductividad y nutrientes
│   │   └── factorial/      Interacción, comparaciones de Tukey y diagnósticos
│   └── reports/            Validación, incidencias y procedencia del Excel
│       └── factorial/      Resumen del análisis y procedencia
├── scripts/                Importación, validación, caracterización y análisis
├── tests/                  Pruebas de importación, validación y análisis factorial
├── README.md               Guía para consultar y reproducir el trabajo
├── requirements.txt        Dependencias de Python
├── run_pipeline.py         Comando principal de procesamiento
└── .gitignore              Reglas para excluir archivos locales de Git
```

### Configuración y datos

| Ruta | Qué contiene |
|---|---|
| [config/](config/) | `experimento.json` guarda el diseño, fechas, unidades, dosis y versión predeterminada. Los otros tres CSV registran la composición de los certificados del INIA, la elaboración de los lotes y la caracterización de los residuos. |
| [data/input/](data/input/) | Copias de los Excel de evaluaciones agronómicas. La versión 04 es la predeterminada y respalda los resultados publicados. Las versiones 01 y 03 conservan el historial de las fichas. |
| `data/raw/` | Carpeta local para los originales de tesis, los certificados, la copia original del Excel y los archivos de correcciones o confirmaciones. Git guarda únicamente el marcador `.gitkeep`. |
| `data/interim/` | Fichas importadas, catálogo, valores y fórmulas por coordenada del Excel y bitácora de correcciones aplicadas. Los archivos se generan localmente y Git guarda únicamente el marcador `.gitkeep`. |
| [data/templates/](data/templates/) | Plantillas para registros de residuos y cosecha, confirmación de aplicaciones y correcciones autorizadas. |

En [data/processed/](data/processed/) están las bases normalizadas. Los valores faltantes se escriben como `NA`.

| Archivo | Qué registra |
|---|---|
| `01_residuos.csv` | Caracterización de los residuos de fruta. |
| `02_elaboracion_biol.csv` | Elaboración de los lotes de biol. |
| `03_composicion_biol.csv` | Caracterización química de los lotes. |
| `04_unidades_experimentales.csv` | Macetas, tratamientos y repeticiones. |
| `05_plantas.csv` | Identificadores de planta y germinación. |
| `06_crecimiento.csv` | Altura y número de hojas por fecha, con procedencia y estado de cada registro. |
| `07_cosecha.csv` | Mediciones de cosecha por planta, incluido el peso fresco. |
| `08_aplicaciones_biol.csv` | Aplicaciones programadas y confirmadas. |

### Resultados, gráficos y reportes

| Ruta | Qué contiene |
|---|---|
| [outputs/analisis/](outputs/analisis/) | `rendimiento_por_maceta.csv` contiene los datos de entrada del análisis y `preparacion_factorial.json` registra cómo se prepararon. |
| [outputs/tables/](outputs/tables/) | Composición química, caracterización de residuos, materiales por lote, volumen obtenido e indicadores descriptivos. |
| [outputs/tables/factorial/](outputs/tables/factorial/) | `anova.csv`, `tukey.csv`, `medias_por_combinacion.csv`, `supuestos.csv` y `residuos.csv`. Aquí los residuos son diferencias entre los valores observados y los ajustados por el modelo. |
| [outputs/figures/](outputs/figures/) | Gráficos de pH, conductividad eléctrica y nutrientes reportados como N, P₂O₅ y K₂O. |
| [outputs/figures/factorial/](outputs/figures/factorial/) | Gráfico de interacción biol × dosis, gráficos de Tukey por combinación y por factor, y gráficos de diagnóstico del modelo. |
| [outputs/reports/](outputs/reports/) | Libro de validación en Excel, CSV de inconsistencias, duplicados, registros por revisar y disponibilidad, y el archivo de procedencia del Excel. |
| [outputs/reports/factorial/](outputs/reports/factorial/) | `resumen.json` indica qué Excel se usó, qué variable se analizó y cuántas macetas, efectos y comparaciones se evaluaron. |

### Documentación y código

| Ruta | Qué contiene |
|---|---|
| [docs/](docs/) | Diseño experimental, diccionario de variables, bitácora de decisiones y plan estadístico. |
| [scripts/](scripts/) | Cuatro scripts principales para importar, validar, caracterizar y analizar. `comun.py` reúne funciones compartidas y `graficos_factorial.py` genera las figuras del modelo. |
| [tests/](tests/) | Pruebas automatizadas de importación, validación y análisis factorial. |
| [.github/workflows/](.github/workflows/) | `tests.yml` ejecuta las pruebas. `procesar-datos.yml` permite generar y descargar productos del procesamiento como artefactos. |

## Qué se analizó con ANOVA y Tukey

La **maceta** es la unidad experimental porque el tratamiento se aplicó a toda la maceta. Las tres plantas de cada maceta son submuestras. La variable analizada fue el **peso fresco total en gramos por maceta**, calculado sumando los tres pesos registrados, con cero cuando la planta correspondiente no germinó. El modelo usó 27 macetas, tres por combinación. La maceta testigo se conservó para la descripción.

El **ANOVA factorial de tipo II** evalúa si el rendimiento medio cambia según el tipo de biol, la dosis o la interacción entre ambos. La interacción pregunta si el efecto de la dosis varía según el tipo de biol.

| Efecto | F | Valor p |
|---|---:|---:|
| Tipo de biol | 2,324 | 0,1266 |
| Dosis | 2,574 | 0,1039 |
| Biol × dosis | 0,321 | 0,8601 |

Los tres valores p superaron 0,05. Con estos datos, el ANOVA no detectó diferencias estadísticamente significativas por tipo de biol, por dosis ni por su interacción. Este resultado deja incertidumbre sobre la magnitud de las diferencias. El corrido incluyó Shapiro–Wilk para los residuos y Levene por combinación, además de los gráficos de diagnóstico. [Tabla del ANOVA](outputs/tables/factorial/anova.csv) · [Pruebas de supuestos](outputs/tables/factorial/supuestos.csv)

**Tukey** estima diferencias entre pares de medias y ajusta las comparaciones por familia. El análisis incluye 36 pares entre las nueve combinaciones, tres entre las medias de biol y tres entre las medias de dosis. Ninguna de las 42 comparaciones fue significativa al 5 %. En los gráficos, el punto representa la diferencia estimada, la barra horizontal es el intervalo simultáneo del 95 % y la línea punteada vertical marca el cero. Si la barra incluye el cero, esa comparación no alcanza significación al 5 %. [Tabla de Tukey](outputs/tables/factorial/tukey.csv) · [Gráficos factoriales](outputs/figures/factorial/)

## Reproducir el ANOVA y Tukey con Python

Desde la carpeta principal, con Python 3.12 y el entorno configurado como se indica abajo, ejecuta estos dos comandos en orden.

```bash
python run_pipeline.py --version 04
python -m scripts.04_analisis_factorial --ejecutar
```

El primer comando procesa el Excel 04. El segundo prepara la base por maceta y calcula el ANOVA, las comparaciones de Tukey, los diagnósticos y las figuras. Se necesita la carpeta completa porque el script usa los módulos, datos y configuración del repositorio. Puedes usar otro equipo con Python 3.12 y las dependencias de `requirements.txt`.

## Si necesitas trabajar en SPSS

El análisis del informe se realizó en **Python**. El archivo que se puede transferir a SPSS es el [CSV de rendimiento por maceta](outputs/analisis/rendimiento_por_maceta.csv). Puedes importarlo como archivo de texto delimitado por comas, con encabezados y punto como separador decimal, y guardarlo como `.sav` desde SPSS si te lo solicitan.

1. Para el modelo factorial, selecciona las 27 macetas con `es_testigo = false`. La maceta con `es_testigo = true` sirve para descripción.
2. En **Analizar → Modelo lineal general → Univariante**, usa `rendimiento_g_maceta` como variable dependiente y `tipo_biol` y `dosis_ml_l` como factores fijos. Aunque la dosis figure como número, introdúcela como factor categórico. Incluye los dos efectos principales, la interacción y las sumas de cuadrados de tipo II.
3. Si necesitas cotejar Tukey, usa la misma familia de comparaciones, el cuadrado medio residual y los grados de libertad del modelo factorial. El repositorio compara las nueve combinaciones y, por separado, las medias marginales de biol y dosis. Una salida de SPSS configurada solo para los factores por separado cubre únicamente esas comparaciones marginales.

El repositorio incluye los scripts de Python, el CSV y los resultados publicados. La ruta de SPSS describe cómo trasladar los datos y especificar el modelo. El corrido documentado y verificado corresponde al entorno Python.

## Cómo reproducir el procesamiento con Python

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

En Windows puedes crear el entorno con `py -3.12 -m venv .venv` y usar `.venv\Scripts\python.exe` en lugar de `python` en cada comando. Por ejemplo, `.venv\Scripts\python.exe -m pip install -r requirements.txt` instala las dependencias en ese entorno.

## Procesar en GitHub Actions

En **Actions**, abrir **Procesar datos experimentales**, pulsar **Run workflow**, elegir la rama y seleccionar la versión. El artefacto `datos-experimentales-vNN` reúne las bases, tablas, figuras, reportes y la procedencia. Para la versión 04 también prepara la base por maceta. Para repetir el ANOVA y Tukey, ejecuta el comando de Python con `--ejecutar`. El workflow usa permisos de solo lectura. GitHub habilita el lanzamiento manual cuando el archivo del workflow está presente en la rama predeterminada.

## Registrar una revisión

Copiar la plantilla [correcciones.csv](data/templates/correcciones.csv) a `data/raw/` cuando el investigador autorice cambios. Registrar el nombre del Excel, la hoja exacta, la fila física, el campo canónico, el valor original, el valor corregido, el motivo, el responsable y la fecha. Consultar los nombres de campo en el [diccionario](docs/diccionario_variables.md). Usar `NA` para celdas sin valor. El programa aplica las correcciones que indiquen el nombre exacto del Excel seleccionado, comprueba el original, rechaza correcciones repetidas y escribe la bitácora local en `data/interim/correcciones_aplicadas.csv`.

Para confirmar aplicaciones, copiar [aplicaciones_confirmadas.csv](data/templates/aplicaciones_confirmadas.csv) a `data/raw/` y registrar cada unidad y fecha con una referencia breve a la evidencia. El proceso conserva la distinción entre eventos programados y confirmados. Las plantillas de cosecha y residuos sirven para sistematizar información adicional. El importador de campo lee el Excel y el archivo de correcciones.
