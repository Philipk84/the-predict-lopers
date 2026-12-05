<p align="center"><img src="assets/logo_geovital.png" alt="Logo de GeoVital" width="140"></p>

# GeoVital · the-predict-lopers

Hackathon Loka × WIE ICESI 2026. **Alerta temprana de brotes de dengue en Colombia**: ayuda a una
secretaría de salud a decidir dónde actuar primero, estimando qué territorios superarán lo
esperado en las 4 semanas siguientes a una fecha.

## Demo en línea: <https://geovital.onrender.com/>

- **Sin cuenta:** el inicio, «Riesgo en mi zona» y «Tengo dengue».
- **Con cuenta de personal de salud:** «Por departamento» y «Por municipio». El equipo entrega el
  acceso de demostración; no está en este repositorio.
- Usa el plan gratuito de Render: si nadie la ha abierto en un rato, tarda cerca de 1 minuto en
  responder.

> Los mapas usan datos de **2023 a 2025**. No encontramos casos por municipio de 2026, así que
> los mapas no muestran la situación de hoy.

> Prototipo de hackathon. No es un sistema oficial de vigilancia ni un dispositivo médico.

## El problema

> **En 30 segundos.** En 2024 Colombia tuvo casi cinco veces más casos de dengue que en 2022. Hoy
> una secretaría de salud se entera de un brote cuando ya empezó, porque el canal endémico solo
> dice si un lugar ya pasó su límite. GeoVital estima qué municipios y departamentos lo van a
> superar en las 4 semanas siguientes, para actuar antes. Probado con 2023 y 2024, acierta más
> que el canal, sobre todo en los municipios que todavía están tranquilos.

### Contexto

El dengue es endémico en buena parte de Colombia y llega en olas. Casos de dengue y dengue grave
por municipio en SIVIGILA:

| Año | Casos |
| --- | ---: |
| 2022 | 66.736 |
| 2023 | 127.830 |
| 2024 | 312.154 |
| 2025 | 120.281 (solo dengue, sin dengue grave) |

En 2023 y 2024, **668 de los 729 municipios** que evaluamos tuvieron al menos un brote.

Son los casos con municipio válido en DIVIPOLA. En 2022 la fuente trae 67.031; los 295 restantes
no tienen un municipio reconocible y se descartan (ver «Problemas que encontramos»).

### Cómo se decide hoy

Las secretarías de salud y las IPS se guían por el **canal endémico**: compara los casos de cada
territorio con lo esperado para esa época del año y dice si **ya** está por encima. Es una
herramienta valiosa, pero mira hacia atrás. Cuando avisa, el brote ya empezó, y las acciones de
control llegan tarde.

### El vacío

- **Anticiparse.** Quien decide necesita saber dónde es probable un brote en las próximas semanas,
  para llevar recursos limitados (control de criaderos, fumigación, aviso a las IPS, mensajes a la
  comunidad) a donde más rinden.
- **El municipio que aún está tranquilo.** En 2023-2024 hubo 18.545 fechas de aviso (municipio y
  semana) seguidas de un brote. En **1 de cada 5** (3.854) el municipio todavía no estaba en
  brote en esa fecha. Justo ahí el canal endémico no ayuda.
- **Información separada.** El boletín nacional va por departamento y los municipios hay que
  buscarlos aparte. Un departamento puede verse bien mientras uno de sus municipios se dispara.
- **Las personas.** Falta una forma sencilla de saber cómo está su zona y qué hacer en casa.

### Pregunta

Con los casos que ya se reportan, **¿podemos estimar qué municipios y departamentos superarán su
nivel esperado de dengue en las 4 semanas siguientes, mejor de lo que permite el canal endémico,
y mostrarlo de forma que una secretaría sepa por dónde empezar?**

### A quién afecta

| Quién | Qué necesita decidir |
| --- | --- |
| Secretarías de salud departamentales y municipales | Dónde actuar primero y con qué |
| IPS | Cuándo prepararse para más consultas |
| Personas en zonas de riesgo | Cuándo extremar el cuidado y reconocer las señales de alarma |

### Alcance y límites

- Datos públicos de SIVIGILA 2007-2025. No hay casos por municipio de 2026: los mapas se
  demuestran con 2023 a 2025.
- «Brote» es una definición del proyecto, no la clasificación oficial del INS.
- No usa clima ni población (se probaron y no mejoraron), y supone que los reportes llegan a tiempo.
- El preaviso a una IPS quedó fuera del alcance: el equipo decidió no abrir más soluciones.

## Qué hace

La página web tiene un inicio que explica qué es y lleva a cada tipo de usuario:

| Página | Para quién | Qué muestra |
| --- | --- | --- |
| **Riesgo en mi zona** | Personas | Mapa por **departamento** con ficha: probabilidad de brote, sus distritos y municipios en la misma semana, y el folleto interactivo "Dengue bajo control" del equipo, hecho en Canva (qué hacer, la casa, síntomas, señales de alarma y dónde consultar; [abrirlo aparte](https://kangaroo-5sbwv4.my.canva.site/)) |
| **Tengo dengue** | Personas con dengue ya diagnosticado | Árbol de decisión de gravedad (grupos A, B1, B2 y C de la OPS), y recomendaciones |
| **Por departamento** | Secretarías de salud e IPS | Probabilidad de brote por **departamento** (32) en la semana elegida y, si se pide, lo que pasó después y los aciertos en los dos niveles |
| **Por municipio** | Secretarías de salud e IPS | Probabilidad por **municipio** en la misma semana, y lo que pasó después |

Las tres páginas de mapa comparten la semana elegida (de 2023 a 2025; empieza en la última con
resultado conocido, el aviso del 6 dic 2025) y el interruptor «Mostrar lo que pasó después».

**Misma fuente y misma regla en los dos niveles.** Los casos de cada departamento son la suma
de los de sus municipios; los distritos (Barranquilla, Cartagena, Santa Marta, Cali y
Buenaventura) cuentan dentro de su departamento y Bogotá D.C. va aparte. El canal endémico, la
regla de brote, las variables y el tipo de modelo son los mismos para departamentos y
municipios (`src/dengue_ruta/models/departamento.py`). Así el mapa departamental no puede
contradecir al municipal por usar otros datos, y se puede comparar qué tan bien acierta cada
nivel.

## Qué construimos

Todo está en Python y se puede repetir desde cero con un comando.

| Pieza | Qué hace | Dónde |
| --- | --- | --- |
| Extracción | Descarga casos semanales por municipio (SIVIGILA, API de datos.gov.co), DIVIPOLA y contornos, y cuenta los de 2025 desde los microdatos del Portal Sivigila; guarda la procedencia de cada archivo (`.fuente.json`) | `src/dengue_ruta/extract/` |
| Datos | Del archivo crudo (`data/raw/`) a una tabla municipio × semana limpia, con canal endémico, regla de brote y variables; luego a los resultados finales (`data/gold/`) | `src/dengue_ruta/datos/municipios.py` |
| Modelos | Compara reglas simples, regresión logística, bosque aleatorio y boosting con un protocolo fijado antes de la prueba; el mismo modelo para municipios y departamentos | `src/dengue_ruta/models/brote.py`, `models/departamento.py` |
| Mapa | Simplifica los contornos en un archivo liviano, con San Andrés y Providencia en un recuadro | `src/dengue_ruta/datos/mapa_ligero.py` |
| Un comando | `dengue-ruta alerta [--descargar]` rehace todo en orden | `src/dengue_ruta/cli.py` |
| Página web | Streamlit: inicio, «Riesgo en mi zona» (mapa con ficha y folleto de cuidado), páginas por departamento y por municipio con la semana elegida, lo que pasó después y el gráfico de casos y avisos | `app/` |
| Acceso | Cuentas del personal de salud con código de un solo uso mostrado una vez; en disco solo queda su resumen (PBKDF2 con sal) | `src/dengue_ruta/acceso.py` |
| Pruebas | Sumas, misma regla en los dos niveles, que el gráfico marque brote igual que el modelo, que las variables solo usen el pasado, que las cuentas de la limpieza cuadren y que las páginas carguen | `tests/` (pytest) |
| Despliegue | Servicio web en Render que sale de la rama `main` | <https://geovital.onrender.com/> |

## Acceso del personal de salud

Las páginas **Por departamento** y **Por municipio** solo aparecen para
personas con cuenta. El inicio, «Riesgo en mi zona» y «Tengo dengue» son públicos. Cada cuenta la crea quien administra la
página web, **después de consultar a la persona en el [ReTHUS](https://www.sispro.gov.co/central-prestadores-de-servicios/Pages/ReTHUS-Registro-de-Talento-Humano-en-Salud.aspx)**
(consulta pública y gratuita del Ministerio de Salud):

```powershell
python -m dengue_ruta.acceso crear --documento 123456789 --nombre "Ana Gómez" --institucion "Secretaría de Salud" --profesion "Enfermera" --verificado-rethus
python -m dengue_ruta.acceso listar
python -m dengue_ruta.acceso revocar --documento 123456789
```

El comando muestra un código una sola vez; la persona entra con su documento y ese código. Tras
5 intentos fallidos la cuenta se bloquea 15 minutos. Las cuentas quedan en
`data/acceso/personal_salud.json` (no se sube al repositorio).

Límites: la consulta al ReTHUS la hace una persona, no la página web (no hay una consulta oficial
automática abierta). La sesión se cierra al recargar la página. La demo en línea va por HTTPS y
lee las cuentas de un archivo secreto de Render; un uso real necesitaría un ingreso con proveedor
de identidad (`st.login`).

**Brote** significa aquí: los casos de 4 semanas superan lo esperado para ese territorio según
sus años anteriores, con al menos 5 casos. No es la clasificación oficial del INS.

## Qué mejora frente a lo que existe

Hoy el aviso de brote se apoya en el **canal endémico**: el boletín dice qué territorios **ya
están** por encima de lo esperado. Eso llega tarde para el que todavía no empieza. Comparamos el
modelo con dos reglas que usan solo ese canal («el que está en brote sigue en brote» y «el que
ya está cerca del límite»), con nuestra definición de brote, en municipios:

| | Precisión promedio | En municipios que aún no están en brote |
| --- | ---: | ---: |
| 2022 (año de elección): reglas del canal | 0,66 y 0,68 | 0,22 y 0,31 |
| 2022: **bosque aleatorio** | **0,80** | **0,43** |
| 2023-2024 (prueba): reglas del canal | 0,80 y 0,82 | 0,24 y 0,30 |
| 2023-2024: **bosque aleatorio** | **0,90** | **0,48** |

En la prueba, de cada 50 municipios marcados tuvieron brote 48 con el modelo frente a 43 con
las reglas; entre los que aún no estaban en brote, 21 frente a 14 y 17. La ganancia mayor está
justo donde el canal no ayuda: en los brotes que empiezan.

## Qué tan bien funciona

**Por municipio** (prueba 2023-2024, 729 municipios). De cada 50 municipios marcados, cuántos
tuvieron brote en las 4 semanas siguientes:

| Alternativa | Todos | Solo los que no estaban en brote |
| --- | ---: | ---: |
| "El que está en brote sigue en brote" | 43 | 14 |
| "El que ya está cerca del límite" | 43 | 17 |
| **Bosque aleatorio (el que usamos)** | **48** | **21** |

2023 y 2024 fueron años de mucho dengue.

**Prueba extra con 2025**, un año mucho más tranquilo (brote en 15 % de las filas) que no se usó
para entrenar ni elegir nada:

| Municipios, 2025 | Precisión promedio | De cada 50 marcados | Precisión en brotes nuevos |
| --- | ---: | ---: | ---: |
| Sigue en brote | 0,60 | 32 | 0,14 |
| Cerca del límite | 0,64 | 33 | 0,20 |
| **Bosque aleatorio** | **0,79** | **40** | **0,39** |

Por departamento en 2025 se cumplió el 85 % de los avisos y se avisó el 82 % de los brotes
(regla «cerca del límite»: 76 % y 84 %).

**Los dos niveles con la misma vara** (prueba 2023-2024, aviso = probabilidad de 50 % o más):

| Nivel | Avisos que se cumplieron | Brotes que tuvieron aviso | Precisión promedio |
| --- | ---: | ---: | ---: |
| Departamento (32) | 92 % | 83 % | 0,96 |
| Municipio (729) | 84 % | 75 % | 0,90 |

Por departamento, la regla simple «ya está cerca del límite» logra 87 % y 87 %: el modelo
acierta más en sus avisos pero avisa menos brotes. Detalle en
`data/gold/departamento/informe_departamento.md`.

**Dónde falla cada alternativa** (municipios, prueba 2023-2024):

- **Sigue en brote:** no puede avisar un brote que aún no empezó; en esos acierta 14 de 50.
- **Cerca del límite:** solo mira al propio municipio y su semana actual; no ve la tendencia ni
  a los vecinos en brote (17 de 50 en brotes nuevos).
- **Regresión logística:** suma los efectos uno a uno y no capta combinaciones, como casos
  subiendo con vecinos en brote; queda por debajo de los árboles (0,86 frente a 0,90).
- **Bosque aleatorio (el elegido):** en brotes nuevos, 29 de cada 50 avisos no se cumplen; en
  departamentos grandes apenas supera a la regla simple y avisa algo menos brotes que ella
  (83 % frente a 87 %).
- **Boosting:** empata con el bosque (0,90) pero es más complejo de ajustar y explicar; la regla
  fijada antes de la prueba elige el más simple a menos de 0,01.

**Clima y población:** se probaron en la alerta municipal y no la mejoraron (la mejor versión
subió 0,001 en precisión promedio, y se pedía 0,010).

Comparación completa: [docs/modelos.md](docs/modelos.md).

## Por qué aprendizaje automático y no una regla simple

Una secretaría de salud podría avisar con una regla: «el municipio que está en brote sigue en
brote» o «el que ya está cerca de su límite tendrá brote». Las comparamos con el modelo en los
mismos años de prueba (2023-2024), que el modelo no vio al entrenar. Cifras de
`data/gold/brote/informe_brote.md` y `data/gold/departamento/informe_departamento.md`.

**Por municipio** (729 municipios):

| Alternativa | Precisión promedio | AUC | Aciertos en los 50 primeros | Precisión promedio en brotes nuevos |
| --- | ---: | ---: | ---: | ---: |
| Sigue en brote | 0,800 | 0,874 | 86 % | 0,238 |
| Cerca del límite | 0,815 | 0,891 | 86 % | 0,297 |
| **Bosque aleatorio** | **0,900** | **0,931** | **96 %** | **0,479** |

- La mejora en precisión promedio frente a «sigue en brote» está entre 0,079 y 0,128 (intervalo
  de confianza del 95 %, remuestreando bloques de semanas), y frente a «cerca del límite», entre
  0,065 y 0,113. En brotes nuevos, donde las reglas casi no ayudan, la mejora es mayor: entre
  0,211 y 0,264, y entre 0,148 y 0,206.
- La probabilidad es creíble: cuando el modelo dice 50-75 %, hubo brote en el 67 % de los casos;
  cuando dice 75-100 %, en el 95 %; cuando dice menos de 10 %, en el 2 %. Brier 0,103 frente a
  0,267 si se usa siempre la frecuencia histórica.

**Por departamento** (32), con avisos desde 50 %:

| Alternativa | Precisión promedio | AUC | Avisos cumplidos | Brotes avisados |
| --- | ---: | ---: | ---: | ---: |
| Sigue en brote | 0,936 | 0,949 | 87 % | 85 % |
| Cerca del límite | 0,947 | 0,960 | 87 % | 87 % |
| **Bosque aleatorio** | **0,960** | **0,968** | **92 %** | **83 %** |

Aquí la ventaja es pequeña: con departamentos grandes, la regla simple ya acierta mucho. El
modelo se equivoca menos al avisar, pero avisa algo menos brotes. Su calibración también es
razonable, aunque entre 50 y 75 % se queda corto (hubo brote el 76 % de las veces).

El valor del modelo está sobre todo en los municipios y en los brotes que empiezan, que es donde
una secretaría necesita anticiparse. En 2025, un año tranquilo,
todas las alternativas acertaron menos y la ventaja del bosque por municipio fue mayor.

## De los datos crudos a la página web

| Paso | Qué se hace | Código | Resultado |
| --- | --- | --- | --- |
| Fuente | Casos semanales de dengue (210) y dengue grave (220) por municipio: datos.gov.co (2007-2024) y microdatos del Portal Sivigila (2025, solo dengue 210); DIVIPOLA; contornos geoBoundaries | `extract/sivigila_municipios.py`, `extract/microdatos.py`, `extract/limites.py` | `data/raw/municipios/`, `data/raw/mapa/` (cada archivo con su `.fuente.json`) |
| Limpieza | Se suman los dos eventos; 2022 sale del histórico y 2023-2024 del reciente (en 2022 los dos suman lo mismo: `cruce_2022.json`); semana sin registro = 0; se descartan códigos sin municipio en DIVIPOLA (11.413 casos); falla si hay duplicados | `datos/municipios.py` (lista `DECISIONES`) | Tabla municipio × semana |
| Integración | Canal endémico (5 años anteriores), regla de brote y variables; departamentos = suma de sus municipios con la misma regla; contornos cruzados con DIVIPOLA por nombre y ubicación (1.121 de 1.122) | `datos/municipios.py`, `models/departamento.py`, `datos/mapa.py`, `datos/mapa_ligero.py` | `brote/municipio_semana.csv.gz`, contornos |
| Modelo y tabla final | Bosque aleatorio entrenado 2012-2022, probado 2023-2024, en los dos niveles | `models/brote.py`, `models/departamento.py` | `data/gold/brote/`, `data/gold/departamento/`, `data/gold/mapa/` con sus informes `.md` |
| App | Lee solo `data/gold/`; no descarga ni entrena | `app/` | Las tres páginas de mapa |

Comando: `dengue-ruta alerta` (con `--descargar` vuelve a bajar las fuentes). Columnas de cada
tabla: [docs/diccionario_de_datos.md](docs/diccionario_de_datos.md).

## Problemas que encontramos y cómo los resolvimos

Cifras de calidad de la tabla municipal (`data/gold/brote/metricas_brote.json`): 1.754.146 casos
en los archivos crudos; 11.413 sin municipio válido (0,7 %) y 2 de municipios que solo aparecen en
2025, descartados; 0 duplicados; 0 semanas inválidas; 1.742.731 casos en la tabla final, de 1.078
municipios y 992 semanas (2007-2025). El proceso completo, año por año:
[docs/limpieza_de_datos.md](docs/limpieza_de_datos.md).

| Problema | Cómo lo resolvimos |
| --- | --- |
| SIVIGILA publica los municipios en dos conjuntos (hasta 2022 y desde 2023) que se cruzan en 2022 | Se comprobó que en 2022 los dos suman igual (67.031 = 67.031, `cruce_2022.json`) y se toma cada año de uno solo |
| Casos con código de municipio desconocido o del exterior | Se descartan (11.413 casos) y queda registrado en `DECISIONES` |
| Semanas sin registro en un municipio | Se toman como 0 casos, no como dato faltante |
| Barranquilla, Cartagena, Santa Marta, Cali y Buenaventura aparecían como si fueran departamentos | Cuentan dentro de su departamento; solo Bogotá D.C. va aparte |
| El mapa departamental venía de otra fuente (boletín INS) y podía contradecir al municipal | Ahora el departamento es la suma de sus municipios, con la misma regla y el mismo modelo |
| Los contornos de geoBoundaries no traen código DIVIPOLA | Se cruzan por nombre y ubicación: 1.121 de 1.122 municipios |
| Mapiripana (Guainía) venía sin código y dejaba un hueco en el mapa | Se une a Barrancominas, municipio del que hace parte desde 2019 |
| Al simplificar cada contorno por separado quedaban huecos entre vecinos | Se parte de los originales, que comparten sus puntos de límite |
| Nuevo Belén de Bajirá (Chocó) no tiene contorno en la fuente | Aparece en las tablas; el mapa lo indica en su nota |
| San Andrés y Providencia quedan lejos y casi no se ven | Van en un recuadro ampliado; una prueba verifica que no tape el continente |
| Los contornos completos pesan demasiado para la página web | Cada tramo de límite se simplifica una sola vez para los dos vecinos (`mapa_ligero.json`) |
| datos.gov.co llega solo hasta 2024 por municipio | 2025 se arma contando los microdatos del Portal Sivigila (`extract/microdatos.py`); al repositorio solo pasan los conteos |
| Belén de Bajirá cambió de código (27086 hasta 2023, 27493 desde 2024) | **Sin resolver:** se descartan 94 casos del código viejo y el municipio nuevo queda sin historia, así que sus brotes no son confiables |
| Municipios con muy pocos casos dan brotes por azar | Solo se evalúan los que tienen 20 o más casos en el último año |

## Instalación y ejecución

**Necesita:** [Git](https://git-scm.com/downloads), [Python](https://www.python.org/downloads/)
3.11 o superior (en Windows, marque «Add python.exe to PATH» al instalar) e internet. Los datos y
resultados que usa la web ya vienen en el repositorio: no hay que descargar ni entrenar nada.

### 1. Descargar el proyecto

```powershell
git clone https://github.com/Philipk84/the-predict-lopers.git
cd the-predict-lopers
```

### 2. Instalar

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

macOS o Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

### 3. Abrir la web

```powershell
streamlit run app/streamlit_app.py
```

Se abre en <http://localhost:8501>. La primera vez Streamlit puede pedir un correo en la terminal:
deje el campo vacío y presione Enter. Para detenerla, `Ctrl+C`.

### 4. Comprobar que todo funciona (opcional)

```powershell
pytest
ruff check .
```

### Si algo falla

| Problema | Solución |
| --- | --- |
| PowerShell no deja ejecutar `Activate.ps1` | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned` y active de nuevo |
| `python` no se reconoce (Windows) | Use `py -m venv .venv` para crear el entorno |
| `streamlit` o `dengue-ruta` no se reconoce | El entorno no está activo: repita la línea de activación |
| El puerto 8501 está ocupado | `streamlit run app/streamlit_app.py --server.port 8502` |
| El mapa se ve sin fondo | El mapa de fondo necesita internet |

## Despliegue en Render

La demo es un *Web Service* de Python conectado a la rama `main`, en el plan gratuito.

| Campo | Valor |
| --- | --- |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `mkdir -p data/acceso && cat /etc/secrets/personal_salud.json > data/acceso/personal_salud.json; streamlit run app/streamlit_app.py --server.address 0.0.0.0 --server.port $PORT --server.headless true` |
| Secret File | `personal_salud.json`, con las cuentas creadas con `dengue_ruta.acceso` |

La versión de Python sale de `.python-version` y las de las librerías de `requirements.txt`. El
archivo de cuentas nunca se sube al repositorio.

## Reconstruir los resultados (opcional)

Solo hace falta si quiere volver a descargar los datos o entrenar los modelos. Estos pasos
sobrescriben archivos de `data/`.

### Reconstruir la alerta de brotes

Un solo comando hace todos los pasos en orden (unos 3 minutos):

```powershell
dengue-ruta alerta                  # con los datos que ya están en data/raw/
dengue-ruta alerta --descargar      # vuelve a bajar casos, DIVIPOLA y contornos
python -m dengue_ruta.models.actual              # contraste con el boletín del INS
python -m dengue_ruta.models.validacion_2026     # comparación con 2026
python -m dengue_ruta.models.experimento_clima   # probar clima y población
```

Los pasos, por si se quieren correr uno a uno:

```powershell
python -m dengue_ruta.extract.sivigila_municipios   # casos 2007-2024, coordenadas y cruce_2022.json
python -m dengue_ruta.extract.limites               # contornos municipales
python -m dengue_ruta.extract.microdatos ARCHIVO.xlsx  # opcional: 2025 desde los microdatos descargados
python -m dengue_ruta.models.brote                  # municipios: entrena y compara (unos 2 min)
python -m dengue_ruta.datos.mapa                    # cruza contornos con códigos DIVIPOLA
python -m dengue_ruta.datos.mapa_ligero             # contornos del mapa
python -m dengue_ruta.models.departamento           # departamentos: suma de municipios, misma regla
python -m dengue_ruta.models.actual                 # opcional: contraste con el boletín INS 2026
```

`models.actual` es un análisis aparte con el boletín del INS: la app no lo muestra. Usa `data/raw/boletin/boletin_2026_se47_tabla13.csv`, que ya está en el
repositorio. Para volver a extraerlo, descargue el boletín de la semana 47 del INS y ejecute
`python -m dengue_ruta.extract.boletin RUTA_DEL_PDF` (necesita `pdftotext`, incluido en Git
para Windows).

### Reconstruir los datos clínicos y el pronóstico de Cali (no se muestran en la página web)

El archivo de Brasil (136 MB) no está en el repositorio. Sin él, `dengue-ruta run` omite el paso
`dengue`; el Modelo A se entrena igual con la tabla ya construida
(`data/gold/clinica/casos_dengue.csv`). Cómo conseguirlo: [docs/fuentes.md](docs/fuentes.md).

```powershell
dengue-ruta download sivigila era5 ideam cohort   # IDEAM tarda varios minutos
dengue-ruta run                            # todo; o: run casos | clima | clinica | dengue | union
dengue-ruta forecast                       # Modelo B: pronóstico semanal de Cali
dengue-ruta clinical                       # Modelo A: clasificador de dengue (no se usa en la página web)
```

## Estructura

```text
app/                  Web (Streamlit): inicio, ingreso, riesgo en mi zona, tengo dengue,
                      por departamento y por municipio
.streamlit/           Tema de la página web (colores y letras)
src/dengue_ruta/
  extract/            Descargas: casos por municipio, microdatos 2025, contornos, boletín, clima, cohorte
  datos/              Limpieza y variables: municipios, mapa, casos, clima, clinica, dengue
  models/             brote.py (municipios) · departamento.py (suma de municipios) · actual.py (boletín, contraste) · forecast.py · clinical.py
  vista_mapa.py       Colores, nombres y contornos de las páginas de mapa
  acceso.py, sesion.py Cuentas del personal de salud y su sesión en la página web
  triage.py           Árbol de gravedad (guía OPS)
  store.py            Preavisos a una IPS (fuera del alcance; ya no se usa en la página web)
sql/                  Transformaciones de las vistas Paciente e IPS
data/raw/             Fuentes descargadas + *.fuente.json (procedencia)
data/gold/            brote/ · departamento/ · actual/ y las tablas, métricas y reportes de lo demás
tests/                Chequeos de datos, modelos y páginas
docs/                 Limpieza de datos, diseño, modelos, diccionario y fuentes
assets/               Logo de GeoVital
requirements.txt      Versiones que usa el despliegue (con .python-version)
```

## Fuentes

| Fuente | Uso |
| --- | --- |
| SIVIGILA (INS), datos.gov.co `4hyg-wa9d` y `wns8-p38i` | Casos semanales de dengue por municipio, 2007-2024 |
| Portal Sivigila (INS), microdatos 2025 del evento 210 | Casos por municipio de 2025 |
| Boletín Epidemiológico Semanal 47 de 2026 (INS), tabla 13 | Solo contraste (`models.actual`); no alimenta los mapas |
| DIVIPOLA (DANE), datos.gov.co `gdxc-w37w` | Códigos, nombres y coordenadas |
| geoBoundaries ADM2 (límites DANE 2020, CC BY 4.0) | Contornos municipales |
| IDEAM y ERA5 por Open-Meteo | Clima del pronóstico de Cali |
| Cohorte de Malasia y SINAN de Brasil 2026 | Modelo A experimental |

Enlaces, citas y condiciones de uso: [docs/fuentes.md](docs/fuentes.md).

## Aprendizajes y rutas que descartamos

GeoVital no empezó como una alerta de brotes. Durante el hackathon se llamó DengueRuta; el
código conserva ese nombre (paquete `dengue_ruta`, comando `dengue-ruta`).

**La primera idea: un filtro antes del centro de salud.** Muchas personas van a urgencias por
falta de información con algo que no es grave y que se maneja con reposo, y eso congestiona los
centros de salud. Queríamos una página web en la que la persona contestara una encuesta y un
modelo, entrenado con muchos datos, estimara si tenía dengue y la clasificara en los grupos A, B,
C o D según la gravedad. Así recibía una orientación antes de ir al médico. Las encuestas llegaban
además al centro de salud, y con ellas un segundo modelo diría cuándo venía un brote y cuándo
prepararse. La propuesta escrita está en la
[definición inicial](docs/DengueRuta-definicion-del-proyecto.md) (en esa versión, para Cali y una
IPS de demostración).

**Qué mostraron las pruebas** (cifras completas en [docs/modelos.md](docs/modelos.md)):

| Lo que probamos | Qué pasó | Qué hicimos |
| --- | --- | --- |
| **Modelo A: ¿tiene dengue?** Síntomas que una persona puede contar en línea; 4.999 adultos de Malasia y Brasil | AUC 0,58: apenas mejor que adivinar (0,5). Con 12.378 personas y más síntomas solo llega a 0,61 | No se usa: un «no parece dengue» poco fiable podría retrasar una consulta |
| **Modelo B: casos de la próxima semana en Cali**, con y sin clima | Ganó repetir el conteo de esta semana; el clima no mejoró de forma medible | Se dejó la regla simple |
| **Página por departamento con el boletín del INS 2026** | Usaba otra fuente y otra definición de «normal» que el mapa municipal: los dos mapas podían contradecirse | El departamento pasó a ser la suma de sus municipios, con la misma regla y el mismo modelo; el boletín queda como contraste |
| **Mapa con los contornos tal como vienen** | Huecos (Mapiripana), distritos mostrados como departamentos y San Andrés casi invisible | Cruce con DIVIPOLA, distritos dentro de su departamento y recuadro para las islas |

Además, el modelo de brotes a partir de las encuestas necesitaba encuestas reales que llegaran
a los centros de salud. Esos datos no existen todavía: la demo solo podía usar encuestas
ficticias, y con ellas no se puede entrenar ni evaluar un modelo.

**El cambio.** El modelo de «¿tiene dengue?» acertó 56 % de las veces en la prueba. Para una
decisión de salud es muy bajo: equivocarse con casi la mitad de las personas puede mandar a casa
a alguien que necesitaba atención. Más datos no lo mejoraron, y no teníamos datos realmente
confiables de pacientes de Colombia para validarlo.

Por eso pasamos al plan B. La alerta de brotes ya estaba en la idea original, pero como un
complemento de las encuestas. Con los casos semanales de SIVIGILA por municipio (2007-2024) se
podía hacer con datos reales y confiables, así que se volvió el centro del proyecto.

De la primera idea queda lo que sí es confiable para las personas: el folleto de cuidado en
«Riesgo en mi zona» y la página «Tengo dengue». Esta ya no intenta adivinar si alguien tiene
dengue con un modelo: para quien ya tiene el diagnóstico, sigue el árbol de gravedad de la guía de
la OPS (grupos A, B1, B2 y C), que se puede explicar y no necesita pacientes etiquetados
([detalle](docs/modelos.md)). El preaviso a la IPS y su tablero quedaron fuera del alcance: el
equipo decidió no abrir más soluciones.

**Lo que aprendimos**

- **Comparar siempre con lo simple.** En el pronóstico de Cali, repetir el último conteo le ganó a
  cinco modelos. En la alerta de brotes, el modelo sí supera a las reglas simples. Sin esa
  comparación no sabríamos cuál de los dos casos teníamos.
- **El límite puede estar en la información, no en la cantidad de datos.** Los síntomas que una
  persona puede contar se parecen mucho entre el dengue y otras fiebres: más filas no ayudaron.
- **Más historia y más lugares sí ayudan.** Tres años de una ciudad dan poco de dónde aprender;
  18 años de más de mil municipios permiten que el modelo reconozca cómo empiezan los brotes.
- **Fijar la regla de elección antes de ver la prueba.** Así el resultado no se acomoda a lo que
  se quiere mostrar. Cuando vimos algo antes de tiempo (2024 en el pronóstico de Cali), lo
  declaramos.
- **Una sola fuente y una sola regla.** Dos mapas con datos distintos confunden más de lo que
  ayudan; la congruencia también permite medir qué tan bien acierta cada nivel.
- **Decir dónde falla.** Cada alternativa tiene su punto débil, y el modelo elegido también (ver
  «Dónde falla cada alternativa»).

## Límites

- La alerta no usa clima ni población: se probaron y no mejoraron ([detalle](docs/modelos.md)).
- Los mapas llegan a 2025 y no muestran la situación de hoy. 2025 solo incluye dengue (210):
  falta dengue grave (220), cerca del 1 % de los casos.
- **Muchos brotes nuevos se escapan:** con avisos desde 50 %, en 2023-2024 se detectó el 17 % de
  los brotes en municipios que aún no estaban en brote (13 % en 2025).
- Belén de Bajirá (Chocó) cambió de código en 2024 y quedó sin historia: sus avisos no son
  confiables ([detalle](docs/limpieza_de_datos.md)).
- La demo en línea usa el plan gratuito de Render y se duerme si nadie la usa.
- Las cifras de 2026 son preliminares.
- Un departamento en rojo no significa que todos sus municipios lo estén.
- Los municipios con menos de 20 casos en el último año no se evalúan (gris en el mapa).
- Las acciones sugeridas las redactó el equipo; no son un protocolo oficial.
- El árbol de gravedad sigue la guía de la OPS, con algunas decisiones del equipo, y no lo ha
  revisado personal de salud.

## Documentos

[Limpieza de datos](docs/limpieza_de_datos.md) · [Diseño](docs/arquitectura.md) ·
[Modelos](docs/modelos.md) ·
[Datos](docs/diccionario_de_datos.md) · [Fuentes](docs/fuentes.md) ·
[Definición inicial del proyecto](docs/DengueRuta-definicion-del-proyecto.md) ·
[Reparto del trabajo](docs/plan_equipo.md)

## Créditos

El folleto «Dengue bajo control» lo diseñaron en Canva Valeria Calvache Ramirez y David Santiago
Galvez Muñoz, del equipo.

La estructura toma como guía
[davidvanegas2/dengue-pipeline](https://github.com/davidvanegas2/dengue-pipeline) (MIT).
Ver [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
