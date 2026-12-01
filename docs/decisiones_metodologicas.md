# Decisiones metodológicas de la Fase 01

Se cotejaron el proyecto de investigación, el informe de tesis y las tres pestañas del Excel. Los originales se conservaron en `data/raw/`. La versión `data/input/bases_de_datos_01.xlsx` conserva todas las celdas, las fórmulas y la caché del original, con los metadatos de autor, ruta local e impresora retirados. Los CSV de residuos y elaboración se transcribieron de la metodología y sus tablas. Los 42 valores de composición coinciden con los certificados del INIA emitidos el 22 de octubre de 2026 (páginas 54 a 56 del informe, en el orden plátano, piña y papaya).

## Revisión inicial de la versión 01

| Observación | Resultado del cotejo |
|---|---|
| P9 | Las seis filas 53–58 de `inst_002` contienen altura 0 y hojas 0. Cosecha, fila 10, indica «No germino». Se conserva la codificación original. |
| P27 | `T1C3R2` en ambas fichas. Crecimiento, filas 161–166, tiene ceros en ambas variables y cosecha, fila 28, contiene mediciones positivas de raíz y bulbo. |
| Rangos 402–455, 456–509 y 566–619 | En `inst_002` contienen, respectivamente, 54 filas de datos, 25 de ellas con mediciones, 53 filas de datos con mediciones vacías y 0 filas de datos. No se encontró coincidencia de bloques con mediciones entre esos rangos ni claves planta–fecha duplicadas. |
| Identificación en papaya | Los códigos T3 de crecimiento y cosecha coinciden al normalizar mayúsculas y acentos. P75 tiene mediciones de crecimiento en las filas 449–451 y «No germino» en cosecha, fila 76. |
| Otros cruces | P36 y P45 también tienen medidas positivas de crecimiento y «No germino» en cosecha. P3 figura con código testigo `T0C0R1` y etiqueta «PIÑA» en las filas 21–22 de crecimiento. |
| Peso fresco | Las 84 filas de cosecha carecen de peso fresco de bulbo. Se conserva `NA` en gramos. |
| Testigo | Se registró una unidad testigo con tres plantas. |
| Cronología | La fecha provisional del 24 de octubre originó 336 avisos para E03–E06, incluidas filas sin mediciones, y un aviso de fecha pendiente. La cosecha confirmada del 24 de noviembre resuelve esos 337 avisos. |

En crecimiento hay 504 claves únicas, 265 filas con medición de altura y hojas, y 239 filas sin ambos valores. En cosecha hay 78 filas con las tres medidas dimensionales. Se conservaron milímetros para altura y diámetros. Los ceros registrados se contabilizan como valores presentes para el resumen de disponibilidad y requieren interpretación cuando existen cruces contradictorios.

## Información confirmada en la Fase 01.1

El investigador confirmó la siembra del 5 de octubre de 2026, la primera aplicación el 19 de octubre y la frecuencia semanal cada lunes. Confirmó la cosecha para el 24 de noviembre de 2026, a los 50 DDS. La altura de planta y el diámetro del bulbo están expresados en milímetros. Se elaboró un lote por tipo de fruta.

El calendario teórico abarca los seis lunes hasta la cosecha. La confirmación de la fecha de inicio se registra a nivel del experimento. La confirmación de aplicaciones individuales requiere evidencia por unidad y fecha, con revisión específica para el 23 de noviembre.

## Revisión de la versión 03

El Excel entregado contiene cuatro hojas. `datos` es el catálogo. `inst_001`, `inst_002` e `inst _003_rev` contienen las fichas de germinación, crecimiento y cosecha. La copia versionada conserva las celdas, fórmulas y caché del adjunto. Se retiraron los metadatos de autor, ruta local e impresora. El Excel original se conserva en `data/raw/`.

- **Germinación.** 75 de 84 plantas germinaron. Las nueve restantes figuran como «no» en `inst_001`, como «No germino» en cosecha y con ceros en ambas variables de crecimiento y las cuatro de cosecha. Se conservan esos ceros tal como están registrados y se identifica su origen. P27, P36, P45 y P75 quedan concordantes entre fichas en esta versión.
- **Crecimiento.** Las 504 combinaciones planta–fecha son únicas y ambas variables están completas. En 450 filas las dos medidas son positivas y en 54 ambas son cero con germinación negativa. P3 sigue figurando como testigo, con la etiqueta «PIÑA» en las filas 18 y 19 de `inst_002`.
- **Cosecha.** Las 84 filas contienen valores para diámetro y longitud de raíz, diámetro del bulbo y peso fresco del bulbo. El peso fresco tiene 75 valores positivos y nueve ceros asociados con plantas que no germinaron. Sigue registrada una sola unidad testigo.

Los factores de biol y concentración y la repetición por planta coinciden en las tres fichas. Estos campos se usan para construir el identificador normalizado de unidad. El código original de tratamiento se conserva en la base de unidades. El cotejo de la versión 03 documentó seis discrepancias entre el catálogo y las fichas.

| Tratamiento | Combinación en `datos` | Combinación en las tres fichas |
|---|---|---|
| T2 | Piña 100 ml/L | Plátano 50 ml/L |
| T3 | Piña 150 ml/L | Papaya 50 ml/L |
| T4 | Plátano 50 ml/L | Piña 100 ml/L |
| T6 | Plátano 150 ml/L | Papaya 100 ml/L |
| T7 | Papaya 50 ml/L | Piña 150 ml/L |
| T8 | Papaya 100 ml/L | Plátano 150 ml/L |

## Unidad experimental confirmada

El investigador confirmó la asignación del tratamiento por maceta. Las tres repeticiones de cada combinación factorial corresponden a tres macetas distintas con tres rabanitos por maceta. Por tanto, las macetas son las unidades experimentales y las plantas dentro de cada maceta son submuestras. El Excel ya registra las repeticiones con R1, R2 y R3 dentro de cada combinación factorial.

## Revisión de la versión 04

El catálogo corregido concuerda con las tres fichas para los códigos T0–T9. La cosecha conserva el diámetro y la longitud de raíz y los 84 pesos frescos. La columna de diámetro del bulbo fue retirada por el investigador. El CSV histórico conserva el campo como `NA` para esta versión.

El rendimiento por maceta suma los tres pesos frescos registrados, incluidos los ceros de las plantas que no germinaron. La preparación reúne 27 macetas factoriales y una unidad testigo para descripción. La etiqueta «PIÑA» en dos filas de crecimiento de P3 sigue pendiente de revisión y corresponde al testigo. El ANOVA factorial y Tukey se ejecutaron con las 27 macetas factoriales de la versión 04. [Resultados](../outputs/tables/factorial/)

La copia versionada conserva las celdas, fórmulas y caché del adjunto. Los metadatos de autor, ruta local e impresora y las capturas incrustadas se retiraron de la copia en Git. El original íntegro se conserva en `data/raw/`.

## Confirmaciones pendientes

1. Orden de E01 respecto de la primera aplicación, aplicaciones efectivamente realizadas por unidad y confirmación específica del 23 de noviembre.
2. Definir cómo se comparará el testigo, para el que se registró una unidad.
3. Revisar la etiqueta de P3 en la ficha de crecimiento. Registrar el cambio autorizado en `correcciones.csv`.
4. Definir la población de análisis si se estima el peso por bulbo producido.
5. Solicitar al laboratorio la denominación e interpretación de «Cec», la base seca o húmeda de los nutrientes, la densidad y el método analítico. Los certificados consignan «Cec (milimhos/cm)» y rotulan C/N con «(%)». Se conservaron los valores numéricos tal como aparecen y queda pendiente aclarar esa rotulación. La caracterización mantiene nutrientes como porcentajes.
6. Confirmar las categorías ambiguas de residuos, en particular «verde, pintón o maduro» para plátano, y documentar cualquier precisión.

Los 80 L se conservan como volumen de trabajo informado. La relación descriptiva entre volumen final y masa de residuo es aproximadamente 6,67 L/kg, calculada con 120 L de biol obtenido y 18 kg de residuo aprovechado. El volumen de trabajo y el volumen final se conservan como magnitudes reportadas por lote.
