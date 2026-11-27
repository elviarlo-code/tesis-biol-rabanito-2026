# Decisiones metodológicas de la Fase 01

Se cotejaron el proyecto de investigación, el informe de tesis y las tres pestañas del Excel. Los originales se conservaron en `data/raw/`. La versión `data/input/bases_de_datos_01.xlsx` conserva todas las celdas, las fórmulas y la caché del original, con los metadatos de autor, ruta local e impresora retirados. Los CSV de residuos y elaboración se transcribieron de la metodología y sus tablas. Los 42 valores de composición coinciden con los certificados del INIA emitidos el 22 de octubre de 2026 (páginas 54 a 56 del informe, en el orden plátano, piña y papaya).

## Revisión del Excel suministrado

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

## Confirmaciones pendientes

1. Orden de E01 respecto de la primera aplicación, aplicaciones efectivamente realizadas por unidad y confirmación específica del 23 de noviembre.
2. Correspondencia entre macetas, unidades, repeticiones y plantas. Confirmar la unidad independiente y revisar la comparación con el testigo.
3. Resolver P3, P27, P36, P45 y P75, y aclarar el significado de los ceros de P9 y las razones de los faltantes. Registrar cambios autorizados en `correcciones.csv`.
4. Recuperar los pesos frescos del bulbo, si se midieron, con sus unidades y procedencia.
5. Solicitar al laboratorio la denominación e interpretación de «Cec», la base seca o húmeda de los nutrientes, la densidad y el método analítico. Los certificados consignan «Cec (milimhos/cm)» y rotulan C/N con «(%)». Se conservaron los valores numéricos tal como aparecen y queda pendiente aclarar esa rotulación. La caracterización mantiene nutrientes como porcentajes.
6. Confirmar las categorías ambiguas de residuos, en particular «verde, pintón o maduro» para plátano, y documentar cualquier precisión.

Los 80 L se conservan como volumen de trabajo informado. La relación descriptiva entre volumen final y masa de residuo es aproximadamente 6,67 L/kg, calculada con 120 L de biol obtenido y 18 kg de residuo aprovechado. El volumen de trabajo y el volumen final se conservan como magnitudes reportadas por lote.
