# Plan estadístico para fases posteriores

Para el primer análisis factorial, la respuesta es el **rendimiento de peso fresco en gramos por maceta**, calculado como la suma de sus tres pesos registrados. Los nueve ceros por falta de germinación contribuyen con cero al rendimiento total de la maceta. Un peso ausente requiere revisión para completar el análisis. La media del peso por bulbo producido responde a otra pregunta y requiere definir su población de análisis.

| Método | Uso previsto y condición de aplicación |
|---|---|
| Estadística descriptiva | Resumir disponibilidad, distribución, ceros, pérdidas y medidas por unidad, tratamiento y fecha. Describir los tres lotes químicos individualmente. |
| ANOVA factorial | Estimar tipo de biol, dosis e interacción para las nueve combinaciones factoriales con tres macetas por combinación. Las observaciones de las plantas se incorporarán según la variable y su agrupación por maceta. Si hay interacción, interpretar efectos simples con estimaciones e intervalos. |
| Evaluación de supuestos | La ejecución genera Shapiro–Wilk para los residuos y Levene por combinación. Revisar también los residuos y observaciones influyentes al interpretar los resultados. |
| Contrastes ortogonales | Preespecificar contrastes lineal y cuadrático para las tres dosis equiespaciadas y documentar el conjunto de comparaciones a evaluar. |
| Tukey | Comparar las nueve medias de combinación con el error residual del modelo factorial. Cuando la interacción tiene p ≥ 0,05, generar también comparaciones de las medias marginales de biol y de dosis, con un ajuste para cada familia. |
| Dunnett | Considerar las comparaciones con el testigo adicional únicamente tras validar la asignación, el número de unidades y el modelo de varianza. La repetición única del testigo impide estimar su varianza propia. |
| Modelos mixtos longitudinales | Modelar fechas o DDS, tratamiento e interacciones, con medidas repetidas por planta y plantas anidadas en la unidad. Evaluar una estructura temporal según los datos válidos. |
| Modelos de conteo | Evaluar Poisson o binomial negativa para hojas, con dispersión y estructura de agrupación revisadas. Confirmar el significado de los ceros antes de modelar. |
| Regresión dosis–respuesta | Explorar una tendencia lineal y curvatura por tipo, dentro de las dosis ensayadas. Documentar la incertidumbre con tres niveles. |
| Correlaciones | Explorar asociaciones entre variables agronómicas a una escala coherente con la unidad experimental. La química de tres lotes aporta solo contexto descriptivo. |
| Componentes principales | Explorar variables agronómicas estandarizadas en unidades comparables si hay tamaño muestral y cobertura suficientes. |
| Incremento respecto al testigo | Estimar la diferencia absoluta y, con denominador válido y positivo, el incremento porcentual del rendimiento frente al testigo. Verificar la incertidumbre de esa comparación. |
| Intervalos y magnitud de efectos | Reportar diferencias en unidades originales, intervalos de confianza y tamaños de efecto junto con la incertidumbre. |

El modelo factorial de efectos fijos estima biol, dosis e interacción con ANOVA de tipo II a α = 0,05. El diseño balanceado esperado tiene 27 macetas factoriales y 18 grados de libertad residuales. La maceta testigo se conserva para descripción. La caracterización química de un lote por fruta sigue siendo descriptiva.

El Excel 04 resuelve las seis discrepancias de tratamiento y omite el diámetro del bulbo. La preparación valida los identificadores, la asignación de plantas y la presencia de los tres pesos por maceta. El ANOVA y Tukey se calculan al lanzar `python -m scripts.04_analisis_factorial --ejecutar` después de preparar las bases. El corrido con datos reales de la versión 04 utilizó las 27 macetas factoriales. A α = 0,05, el modelo no detectó efectos significativos de biol, dosis ni de su interacción. Ninguna de las 42 comparaciones de Tukey resultó significativa. Los intervalos simultáneos y los datos de las macetas permiten examinar la incertidumbre de estas estimaciones. [Tablas del corrido](../outputs/tables/factorial/) · [Gráficos](../outputs/figures/factorial/)
