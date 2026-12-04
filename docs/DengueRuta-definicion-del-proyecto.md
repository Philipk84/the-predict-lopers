# DengueRuta

**Propuesta para el Hackathon Loka · WIE ICESI, Innovando Contra el Dengue**  
**Repositorio propuesto:** `dengue-ruta`  
**Alcance:** una aplicación web, Cali y una institución prestadora de servicios de salud (IPS) de demostración.

## 1. Idea y problema

**DengueRuta orienta a personas con síntomas compatibles con dengue y ayuda a una IPS a prepararse para posibles llegadas.** La persona responde un cuestionario, recibe una orientación sobre el siguiente paso y puede avisar a la IPS si planea acudir. El equipo de salud ve los preavisos de las próximas horas y, en el mismo tablero, un pronóstico semanal de casos notificados en Cali, elaborado con el historial de dengue y datos de lluvia y temperatura.

El proyecto aborda dos decisiones conectadas. Para la persona con fiebre, la decisión es cuándo y dónde buscar valoración. Para la IPS, la decisión es cuándo revisar su preparación ante llegadas anunciadas o una semana con más notificaciones. La hipótesis es que conocer estas señales con anticipación facilita la preparación y puede reducir esperas. Comprobar un efecto sobre la saturación requiere un piloto con una IPS y datos de atención real.

**Usuarios del MVP.** Adultos con síntomas compatibles o sus cuidadores, que usan la vista de orientación, y personal de triaje, admisiones u operaciones de una IPS, que usa el tablero. Cali es el ámbito del pronóstico. El uso de adultos como población inicial es una decisión de alcance para la demo y se apoya en la disponibilidad de una cohorte de adultos para el primer experimento.

## 2. Qué vamos a construir

| Componente | Qué hace | Qué demuestra el MVP |
| --- | --- | --- |
| **Vista paciente** | Recoge síntomas y su evolución, aplica reglas clínicas de seguridad y muestra el siguiente paso. El modelo experimental estima compatibilidad con dengue a partir de los datos que la persona podría aportar. | Un formulario guiado, una orientación explicable y una salida de valoración profesional cuando faltan datos importantes. |
| **Preaviso voluntario** | Registra que la persona planea acudir a una IPS y una franja aproximada de llegada. | Un caso ficticio enviado desde la vista paciente aparece en el tablero de la IPS, con un código y un estado de recepción. |
| **Vista IPS** | Muestra preavisos por franja y prioridad, y el pronóstico municipal de la semana siguiente por separado. | El personal puede revisar posibles llegadas próximas y comparar el pronóstico de una semana histórica con el conteo observado. |

### Orientación del paciente

El cuestionario solicita edad o rango de edad, días desde el inicio de los síntomas, temperatura medida si está disponible y síntomas observables. El formulario ofrece la opción «No sé» cuando una persona no puede responder. La orientación tiene tres rutas de demostración: **ir a urgencias**, **buscar una valoración prioritaria o cita, según la orientación clínica**, y **consultar indicaciones de cuidado y seguimiento en casa cuando corresponda**. La ruta de casa sirve para explicar indicaciones educativas y de seguimiento con respaldo clínico. Un puntaje bajo del modelo nunca autoriza por sí solo quedarse en casa.

Las señales de alarma, como el dolor abdominal intenso, el vómito persistente o el sangrado, activan la orientación a atención inmediata según las reglas clínicas revisadas. La alerta aparece antes de cualquier paso opcional de preaviso. El personal de salud decide la prioridad formal y si se requiere ingreso hospitalario. La demo pública trabaja con **casos ficticios** y muestra que el componente individual está en evaluación. Antes de usarlo con pacientes reales, una IPS tendría que revisar el contenido y validar la orientación con casos locales de personas atendidas por sospecha de dengue, con síntomas de la evaluación inicial y una prioridad de atención asignada por un profesional. [Protocolo de dengue del INS](https://www.ins.gov.co/buscador-eventos/Lineamientos/Pro_Dengue.pdf) · [Ficha de dengue de la OMS](https://www.who.int/news-room/fact-sheets/detail/dengue-and-severe-dengue) · [Guía de diagnóstico de laboratorio de la OMS](https://www.who.int/publications/i/item/B09394).

### Qué significa cada cifra del tablero

- **Próximas horas.** Cantidad de preavisos enviados para la IPS, por franja aproximada y prioridad. Un preaviso representa una intención de acudir. El personal puede marcar la llegada en la demo para mostrar cómo se mediría esa diferencia en un piloto.
- **Próxima semana.** Casos que se estima serán notificados en Cali bajo el evento SIVIGILA `210`. Si la estimación supera un umbral definido con el histórico de entrenamiento, el tablero muestra un aviso para revisar la preparación. Es un indicador municipal de planificación.
- **Capacidad de la IPS.** Una fase posterior puede estimar llegadas efectivas o saturación por turno cuando existan datos propios de llegadas, tiempos de espera y capacidad. Las dos señales del MVP se leen en sus propias unidades y horizontes.

## 3. Fuentes de datos y para qué sirve cada una

| Fuente | Qué contiene y cómo se usará | Acceso |
| --- | --- | --- |
| **Cohorte de Malasia, Ngim et al.** | Primera opción para el clasificador experimental de sospecha en adultos. Son **368 personas adultas con fiebre y sospecha**, de las cuales **167 tuvieron dengue confirmado por laboratorio**. Incluye características, síntomas y pruebas. | [Descarga Excel](https://raw.githubusercontent.com/ciaran-evans/dengue-generalizability/main/data/set-05/dengue-data-05.xls) · [Estudio original](https://journals.plos.org/plosntds/article?id=10.1371/journal.pntd.0009445) |
| **Cohorte de Vietnam, Tuan et al.** | Alternativa para un experimento pediátrico. Incluye **5.726 pacientes de 1 a 15 años**, con **1.698 positivos**, y variables como `Age`, `DayDisease`, `Temp`, `Vomiting`, `Abdo`, `Rash` y `Lab_Confirmed_Dengue`. El diccionario codifica esta última como `1` para sí y `2` para no. | [Descarga CSV](https://cmustatistics.github.io/data-repository/data/dengue.csv) · [Diccionario](https://cmustatistics.github.io/data-repository/medicine/dengue.html) · [Estudio original](https://journals.plos.org/plosntds/article?id=10.1371/journal.pntd.0003638) |
| **Cohorte de Indonesia, Gasem et al.** | Fuente opcional de evaluación externa, si coinciden las variables y definiciones. Incluye **1.486 personas hospitalizadas con fiebre** y **467 diagnósticos de dengue**, además de otras causas de fiebre. La población hospitalizada limita la comparación con el uso comunitario. | [Descarga Excel](https://raw.githubusercontent.com/ciaran-evans/dengue-generalizability/main/data/set-02/dengue-data-02.xlsx) · [Estudio original](https://journals.plos.org/plosntds/article?id=10.1371/journal.pntd.0007927) · [Comparación de cohortes](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0323886) |
| **SIVIGILA, Norte de Santander** | Fuente colombiana para un experimento opcional de **hospitalización observada**. El estudio analizó **8.814 casos confirmados de residentes**, de enero de 2015 a junio de 2019, con síntomas y desenlace de hospitalización. Es una tarea distinta de detectar dengue entre personas con fiebre o asignar la ruta de atención. | [CSV anonimizado](https://github.com/alexacl95/NorteSantanderDengue/blob/master/processed_data.csv) · [Estudio original](https://www.nature.com/articles/s41598-025-22681-0) |
| **Estudio colombiano de síndrome febril que incluye Cali** | Fuente potencial para validación local. Reunió **2.967 personas con fiebre** en Cali, Cúcuta, Villavicencio y Leticia. Registró **615 resultados positivos de dengue** en total. Los autores ofrecen los datos individuales por solicitud. | [Artículo y declaración de disponibilidad](https://doi.org/10.1080/22221751.2022.2136536) |
| **SIVIGILA, conteos semanales de Cali** | Fuente principal del pronóstico. El CSV filtrado por municipio `76001` y evento `210` contiene **156 filas verificadas**, una por cada semana de 2022, 2023 y 2024. Campos principales: `ano`, `semana` y `conteo`. | [CSV de Cali filtrado](https://www.datos.gov.co/resource/wns8-p38i.csv?cod_eve=210&cod_mun_o=76001) · [Ficha del conjunto de datos](https://www.datos.gov.co/Salud-y-Protecci-n-Social/SIVIGILA/wns8-p38i) |
| **ERA5 por Open-Meteo, clima para Cali** | **1.127 días verificados** desde el 1 de diciembre de 2021 hasta el 31 de diciembre de 2024, sin faltantes en temperatura media y precipitación. La consulta usa la zona horaria de Bogotá y un punto de referencia en Cali. Son estimaciones de clima histórico. | [Consulta exacta de temperatura y lluvia](https://archive-api.open-meteo.com/v1/archive?latitude=3.4516&longitude=-76.5320&start_date=2021-12-01&end_date=2024-12-31&daily=temperature_2m_mean,precipitation_sum&timezone=America%2FBogota&models=era5) · [Documentación](https://open-meteo.com/en/docs/historical-weather-api) · [IDEAM como fuente complementaria](https://ideam.gov.co/nuestra-entidad/meteorologia/datos/observados) |

Los preavisos se generan en la app o con datos sintéticos preparados para la demo. Si se busca predecir llegadas reales en una fase posterior, la IPS tendría que aportar registros de atenciones y capacidad, con acceso autorizado. Esa fuente aún no está disponible para el equipo.

## 4. Preparación de los datos y base de datos

1. **Descarga reproducible.** Registrar en el código la URL, los parámetros, la fecha de descarga y la versión de cada fuente. Usar los mismos archivos de entrada para repetir los experimentos. Conservar la procedencia y las condiciones de uso de los datos clínicos.
2. **Limpieza clínica.** Revisar duplicados, unidades, codificación de síntomas, faltantes y valores fuera de rango. Conservar la diferencia entre ausencia de un síntoma y dato desconocido. Usar el diagnóstico documentado por el estudio como etiqueta. Los resultados de pruebas que definen esa etiqueta, el serotipo y los datos posteriores a la consulta quedan fuera de las entradas del modelo web.
3. **Limpieza epidemiológica y climática.** Validar una fila de conteos por municipio y semana. En el clima, sumar la lluvia en milímetros y promediar la temperatura en grados Celsius en semanas epidemiológicas de domingo a sábado. Unir por año y semana, comprobar siete días de clima por semana y generar variables de semanas anteriores. Registrar cualquier hueco con su causa conocida. [Metodología del calendario del INS](https://www.ins.gov.co/Direcciones/Vigilancia/Lineamientosydocumentos/7.%20Metodolog%C3%ADa%20de%20la%20operaci%C3%B3n%20estad%C3%ADsticas%20de%20vigilancia%20de%20eventos%20de%20salud%20p%C3%BAblica.pdf#page=55) · [Calendario epidemiológico 2024](https://portalsivigila.ins.gov.co/Documentos%20compartidos/Calendario%202024.pdf).
4. **Persistencia.** Usar SQLite en la demo. La aplicación carga los resultados de los modelos y guarda los preavisos ficticios. El entrenamiento y sus archivos clínicos se manejan fuera de la aplicación pública.

| Tabla propuesta | Qué guarda |
| --- | --- |
| `series_semanales` | Código de municipio, año, semana epidemiológica, conteo, precipitación acumulada, temperatura media y cobertura del clima. |
| `pronosticos` | Semana de emisión y semana pronosticada, conteo estimado, versión del modelo, umbral y estado del aviso. |
| `preavisos_demo` | Código aleatorio, IPS, hora del aviso, franja de llegada, prioridad orientativa y estado. La demo usa datos ficticios y prescinde de nombres, documentos y direcciones. |

El reporte de calidad debe mostrar filas de entrada y salida, duplicados, faltantes por campo, cobertura por periodo y las decisiones de limpieza. Para los datos clínicos, incluir el número de ejemplos por clase y la cantidad de registros utilizables con las variables elegidas.

## 5. Modelos y evaluación

### Modelo A. Sospecha de dengue en personas con fiebre

**Entrada:** edad, duración de síntomas, temperatura y síntomas que estén documentados de forma comparable y que la persona pueda reportar. **Etiqueta:** positivo o negativo según la definición del estudio. **Salida de investigación:** puntaje de compatibilidad con dengue. La ruta de atención se evalúa por separado y conserva la prioridad de las reglas de seguridad.

Comparar una referencia simple con regresión logística y, si el tiempo alcanza, un árbol de decisión pequeño. Usar los mismos casos de prueba para todas las alternativas. Mantener a cada persona en una sola partición y separar por centro si la estructura de los datos lo permite. Elegir el umbral durante el desarrollo y reservar los casos de prueba para la evaluación final. Mostrar **sensibilidad, especificidad y matriz de confusión**, con atención especial a los falsos negativos y a cuántos casos quedan sin resultado por falta de datos. El modelo de hospitalización de Norte de Santander queda como experimento opcional, con su propia etiqueta.

### Modelo B. Pronóstico semanal de casos notificados en Cali

**Entrada:** conteos recientes, semana del año y, en la versión climática, lluvia y temperatura de semanas ya observadas. **Etiqueta:** conteo del evento `210` en la semana siguiente. **Salida:** conteo previsto y aviso cuando cruza un umbral definido en el periodo de desarrollo.

1. Comparar una referencia que repite el último conteo disponible, un modelo sencillo con historial y estacionalidad, y el mismo modelo incorporando variables climáticas. Una regresión de Poisson regularizada es una opción inicial para los dos últimos experimentos.
2. Desarrollar y ajustar con **2022–2023** en orden temporal. Reservar **2024** para la evaluación final. Simular el pronóstico semana a semana usando valores anteriores al corte. El extracto histórico puede contener ajustes posteriores de vigilancia, por lo que el resultado se presenta como una evaluación retrospectiva.
3. Reportar **error absoluto medio en casos por semana**, semanas de alta actividad detectadas, picos omitidos y falsas alertas. Fijar el umbral con el histórico de desarrollo y registrar el criterio antes de evaluar 2024. La comparación con y sin clima muestra si esas variables aportan suficiente valor para mantenerlas en el modelo presentado.

### Qué se puede demostrar

Para ilustrar el valor operativo, ejecutar el mismo escenario ficticio con una lista de preavisos sin organizar y con el tablero. Medir el tiempo que tarda una persona en encontrar los preavisos prioritarios y el número que identifica correctamente. Documentar que es una prueba simulada, con su tamaño y condiciones. Para comparar con la práctica actual, primero hay que documentar cómo recibe y organiza hoy esa información la IPS. En un piloto, medir el tiempo de antelación de los preavisos, qué porcentaje se convierte en llegada y la evolución del tiempo de espera. Las métricas de predicción y de operación se presentan con sus propios resultados. Los resultados de los modelos y del piloto están pendientes.

## 6. Qué pide el hackathon y cómo responderemos

El reto pide resolver un problema concreto de detección, control o medición del dengue en Colombia, desarrollar una solución con **datos reales** considerando IA o aprendizaje automático, y medir su impacto. Los entregables son un **repositorio público en GitHub con README detallado**, una **demo funcional** mediante enlace, video u otro formato, y una **presentación de seis minutos**. La presentación del reto fija el cierre el **sábado 5 de diciembre de 2026 a las 10:00 a. m.**, hora local de Cali, y asigna **cuatro minutos adicionales** para preguntas.

| Criterio | Peso | Evidencia que presentaremos |
| --- | ---: | --- |
| **C1. Utilidad e impacto** | **25 %** | Identificar al paciente y al personal de la IPS, mostrar una decisión concreta que el sistema apoya y reportar una comparación cuantitativa frente a una referencia, con el alcance de la prueba. |
| **C2. Ingeniería de datos** | **20 %** | Entregar las fuentes verificables, scripts de descarga, limpieza e integración, un diccionario de datos y un reporte reproducible de calidad. Mostrar cómo se resolvieron los problemas encontrados. |
| **C3. Método y evaluación** | **20 %** | Comparar métodos con métricas en los mismos datos de prueba, justificar la opción seleccionada y explicar dónde falla cada alternativa. Mostrar qué aporta el clima y dónde aparecen falsos negativos en el modelo individual. |
| **C4. Presentación** | **20 %** | Explicar el problema, los usuarios, el recorrido y las limitaciones en lenguaje sencillo. Ensayar la demo y preparar respuestas sobre datos, validación y saturación. |
| **C5. Código y producto final** | **15 %** | Mostrar el flujo completo, mantener el código organizado, incluir pruebas básicas e instrucciones que funcionen. Para aspirar al nivel máximo, entregar una demo web desplegada con la que el jurado pueda interactuar. |

La rúbrica califica de 0 a 5 por criterio, pondera sobre 100 y usa **C1 y luego C4** para desempatar. Hay hasta **10 puntos de bonificación**, 5 por cada taller. La presentación menciona al menos dos asistentes y la rúbrica escrita pide mayoría del equipo. Conviene confirmar cuál regla aplica con la organización.

**Materiales del reto utilizados:** *Presentación Reto Hackathon - Participantes*, diapositivas 4–7 y 9, y *Rúbrica Hackathon - Participantes*, hoja «Rúbrica», filas 4–16.

## 7. Orden de construcción y guion de la demo

1. **Datos.** Descargar SIVIGILA de Cali, ERA5 y la cohorte clínica de adultos. Construir las tablas, el diccionario y el reporte de calidad.
2. **Flujo completo.** Construir las vistas paciente e IPS y conectar el envío voluntario a SQLite. Una opción rápida para la demo es Python con Streamlit. Probar cambios de estado y que cada alerta prioritaria aparezca con su motivo.
3. **Evaluación.** Entrenar los modelos, guardar sus métricas y conectar los resultados verificables al tablero. Preparar un escenario de prueba con una semana histórica y casos ficticios que cubran las rutas principales y las respuestas incompletas.
4. **Entrega.** Publicar `dengue-ruta` con un README que explique cómo ejecutar la app, reconstruir los datos, repetir la evaluación y abrir la demo. Incluir una prueba de preaviso, una prueba de prioridad de las señales de alarma y una comprobación de la unión de datos semanales.

| Tiempo | Qué mostrar |
| --- | --- |
| **0:00–0:45** | Problema, población y qué decisión necesita tomar cada usuario. |
| **0:45–2:20** | Cuestionario de una persona ficticia, orientación explicada y envío del preaviso. |
| **2:20–3:25** | Bandeja de la IPS y pronóstico de una semana histórica de Cali. |
| **3:25–4:25** | Fuentes reales, limpieza y separación de los periodos de evaluación. |
| **4:25–5:30** | Métricas obtenidas y decisión del equipo sobre los modelos. |
| **5:30–6:00** | Limitaciones y qué mediría una IPS en un piloto. |
