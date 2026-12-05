# DengueRuta · the-predict-lopers

Hackathon Loka × WIE ICESI 2026. **Alerta temprana de brotes de dengue en Colombia**: ayuda a una
secretaría de salud a decidir dónde actuar primero, estimando qué territorios superarán lo
esperado en las 4 semanas siguientes a una fecha.

> Los mapas usan datos de **2023 y 2024**. Los datos abiertos de SIVIGILA (datos.gov.co) no
> tienen casos por municipio de 2025 ni de 2026, así que la app no muestra la situación de hoy.

> Prototipo de hackathon. No es un sistema oficial de vigilancia ni un dispositivo médico.

## Qué hace

La app tiene un inicio que explica qué es y lleva a cada tipo de usuario:

| Página | Para quién | Qué muestra |
| --- | --- | --- |
| **Riesgo en mi zona** | Personas | Mapa por **departamento** con ficha: probabilidad de brote, sus distritos y municipios en la misma semana, y la guía del folleto "Dengue bajo control" (qué hacer según el color, la casa, síntomas, señales de alarma y dónde consultar) |
| **Por departamento** | Secretarías de salud e IPS | Probabilidad de brote por **departamento** (32) en la semana elegida y, si se pide, lo que pasó después y los aciertos en los dos niveles |
| **Por municipio** | Secretarías de salud e IPS | Probabilidad por **municipio** en la misma semana, y lo que pasó después |

Las tres páginas comparten la semana elegida (de 2023 o 2024; empieza en la última con
resultado conocido, el aviso del 30 nov 2024) y el interruptor «Mostrar lo que pasó después».

**Misma fuente y misma regla en los dos niveles.** Los casos de cada departamento son la suma
de los de sus municipios; los distritos (Barranquilla, Cartagena, Santa Marta, Cali y
Buenaventura) cuentan dentro de su departamento y Bogotá D.C. va aparte. El canal endémico, la
regla de brote, las variables y el tipo de modelo son los mismos para departamentos y
municipios (`src/dengue_ruta/models/departamento.py`). Así el mapa departamental no puede
contradecir al municipal por usar otros datos, y se puede comparar qué tan bien acierta cada
nivel.

## Acceso del personal de salud

Las páginas **Por departamento** y **Por municipio** solo aparecen para personas con
cuenta. «Riesgo en mi zona» y el inicio son públicos. Cada cuenta la crea quien administra la
app, **después de consultar a la persona en el [ReTHUS](https://www.sispro.gov.co/central-prestadores-de-servicios/Pages/ReTHUS-Registro-de-Talento-Humano-en-Salud.aspx)**
(consulta pública y gratuita del Ministerio de Salud):

```powershell
python -m dengue_ruta.acceso crear --documento 123456789 --nombre "Ana Gómez" --institucion "Secretaría de Salud" --profesion "Enfermera" --verificado-rethus
python -m dengue_ruta.acceso listar
python -m dengue_ruta.acceso revocar --documento 123456789
```

El comando muestra un código una sola vez; la persona entra con su documento y ese código. Tras
5 intentos fallidos la cuenta se bloquea 15 minutos. Las cuentas quedan en
`data/acceso/personal_salud.json` (no se sube al repositorio).

Límites: la consulta al ReTHUS la hace una persona, no la app (no hay una consulta oficial
automática abierta). La sesión se cierra al recargar la página. Para publicar la app en
internet hace falta HTTPS y un ingreso con proveedor de identidad (`st.login`).

**Brote** significa aquí: los casos de 4 semanas superan lo esperado para ese territorio según
sus años anteriores, con al menos 5 casos. No es la clasificación oficial del INS.

## Qué tan bien funciona

**Por municipio** (prueba 2023-2024, 729 municipios). De cada 50 municipios marcados, cuántos
tuvieron brote en las 4 semanas siguientes:

| Alternativa | Todos | Solo los que no estaban en brote |
| --- | ---: | ---: |
| "El que está en brote sigue en brote" | 43 | 14 |
| "El que ya está cerca del límite" | 43 | 17 |
| **Bosque aleatorio (el que usamos)** | **48** | **21** |

2023 y 2024 fueron años de mucho dengue: en un año tranquilo habrá menos aciertos.

**Los dos niveles con la misma vara** (prueba 2023-2024, aviso = probabilidad de 50 % o más):

| Nivel | Avisos que se cumplieron | Brotes que tuvieron aviso | Precisión promedio |
| --- | ---: | ---: | ---: |
| Departamento (32) | 92 % | 83 % | 0,96 |
| Municipio (729) | 84 % | 75 % | 0,90 |

Por departamento, la regla simple «ya está cerca del límite» logra 87 % y 87 %: el modelo
acierta más en sus avisos pero avisa menos brotes. Detalle en
`data/gold/departamento/informe_departamento.md`.

Comparación completa y dónde falla cada alternativa: [docs/modelos.md](docs/modelos.md).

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
una secretaría necesita anticiparse. 2023 y 2024 fueron años de mucho dengue; en un año tranquilo
todas las alternativas acertarán menos.

## De los datos crudos a la app

| Paso | Qué se hace | Código | Resultado |
| --- | --- | --- | --- |
| Fuente | Casos semanales de dengue (210) y dengue grave (220) por municipio, SIVIGILA en datos.gov.co, 2007-2024; DIVIPOLA; contornos geoBoundaries | `extract/sivigila_municipios.py`, `extract/limites.py` | `data/raw/municipios/`, `data/raw/mapa/` (cada archivo con su `.fuente.json`) |
| Limpieza | Se suman los dos eventos; 2022 sale del histórico y 2023-2024 del reciente (en 2022 los dos suman lo mismo: `cruce_2022.json`); semana sin registro = 0; se descartan códigos sin municipio en DIVIPOLA (11.413 casos); falla si hay duplicados | `datos/municipios.py` (lista `DECISIONES`) | Tabla municipio × semana |
| Integración | Canal endémico (5 años anteriores), regla de brote y variables; departamentos = suma de sus municipios con la misma regla; contornos cruzados con DIVIPOLA por nombre y ubicación (1.121 de 1.122) | `datos/municipios.py`, `models/departamento.py`, `datos/mapa.py`, `datos/mapa_ligero.py` | `brote/municipio_semana.csv.gz`, contornos |
| Modelo y tabla final | Bosque aleatorio entrenado 2012-2022, probado 2023-2024, en los dos niveles | `models/brote.py`, `models/departamento.py` | `data/gold/brote/`, `data/gold/departamento/`, `data/gold/mapa/` con sus informes `.md` |
| App | Lee solo `data/gold/`; no descarga ni entrena | `app/` | Las tres páginas de mapa |

Comando: `dengue-ruta alerta` (con `--descargar` vuelve a bajar las fuentes). Columnas de cada
tabla: [docs/diccionario_de_datos.md](docs/diccionario_de_datos.md).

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

## Reconstruir los resultados (opcional)

Solo hace falta si quiere volver a descargar los datos o entrenar los modelos. Estos pasos
sobrescriben archivos de `data/`.

### Reconstruir la alerta de brotes

Un solo comando hace todos los pasos en orden (unos 3 minutos):

```powershell
pip install -e .[mapa]              # opcional: shapely, para regenerar los contornos ligeros
dengue-ruta alerta                  # con los datos que ya están en data/raw/
dengue-ruta alerta --descargar      # vuelve a bajar casos, DIVIPOLA y contornos
```

Sin shapely, el paso de contornos ligeros se omite y queda el archivo actual. Los pasos, por si
se quieren correr uno a uno:

```powershell
python -m dengue_ruta.extract.sivigila_municipios   # casos 2007-2024, coordenadas y cruce_2022.json
python -m dengue_ruta.extract.limites               # contornos municipales
python -m dengue_ruta.models.brote                  # municipios: entrena y compara (unos 2 min)
python -m dengue_ruta.datos.mapa                    # cruza contornos con códigos DIVIPOLA
python -m dengue_ruta.datos.mapa_ligero             # contornos del mapa (necesita shapely)
python -m dengue_ruta.models.departamento           # departamentos: suma de municipios, misma regla
python -m dengue_ruta.models.actual                 # opcional: contraste con el boletín INS 2026
```

`models.actual` ya no alimenta ningún mapa; queda como contraste con el boletín. Usa `data/raw/boletin/boletin_2026_se47_tabla13.csv`, que ya está en el
repositorio. Para volver a extraerlo, descargue el boletín de la semana 47 del INS y ejecute
`python -m dengue_ruta.extract.boletin RUTA_DEL_PDF` (necesita `pdftotext`, incluido en Git
para Windows).

### Reconstruir los datos clínicos y el pronóstico de Cali (no se usan en la app)

El archivo de Brasil (136 MB) no está en el repositorio. Sin él, `dengue-ruta run` omite el paso
`dengue`; el Modelo A se entrena igual con la tabla ya construida
(`data/gold/clinica/casos_dengue.csv`). Cómo conseguirlo: [docs/fuentes.md](docs/fuentes.md).

```powershell
dengue-ruta download sivigila era5 ideam cohort   # IDEAM tarda varios minutos
dengue-ruta run                            # todo; o: run casos | clima | clinica | dengue | union
dengue-ruta forecast                       # Modelo B: pronóstico semanal de Cali
dengue-ruta clinical                       # Modelo A: clasificador de dengue (no se usa en la app)
```

## Estructura

```text
app/                  Web (Streamlit): inicio, ingreso, riesgo en mi zona, por departamento, por municipio
.streamlit/           Tema de la app (colores y letras)
src/dengue_ruta/
  extract/            Descargas: casos por municipio, contornos, boletín, clima, cohorte
  datos/              Limpieza y variables: municipios, mapa, casos, clima, clinica, dengue
  models/             brote.py (municipios) · departamento.py (suma de municipios) · actual.py (boletín, contraste) · forecast.py · clinical.py
  vista_mapa.py       Colores, nombres y contornos de las páginas de mapa
  acceso.py, sesion.py Cuentas del personal de salud y su sesión en la app
  triage.py, store.py Reglas de orientación y preavisos
sql/                  Transformaciones de las vistas Paciente e IPS
data/raw/             Fuentes descargadas + *.fuente.json (procedencia)
data/gold/            brote/ · departamento/ · actual/ y las tablas, métricas y reportes de lo demás
tests/                Chequeos de datos, modelos y páginas
```

## Fuentes

| Fuente | Uso |
| --- | --- |
| SIVIGILA (INS), datos.gov.co `4hyg-wa9d` y `wns8-p38i` | Casos semanales de dengue por municipio, 2007-2024 |
| Boletín Epidemiológico Semanal 47 de 2026 (INS), tabla 13 | Solo contraste (`models.actual`); no alimenta los mapas |
| DIVIPOLA (DANE), datos.gov.co `gdxc-w37w` | Códigos, nombres y coordenadas |
| geoBoundaries ADM2 (límites DANE 2020, CC BY 4.0) | Contornos municipales |
| IDEAM y ERA5 por Open-Meteo | Clima del pronóstico de Cali |
| Cohorte de Malasia y SINAN de Brasil 2026 | Modelo A experimental |

Enlaces, citas y condiciones de uso: [docs/fuentes.md](docs/fuentes.md).

## Límites

- La alerta no usa clima ni población.
- Los datos abiertos por municipio llegan hasta 2024: la app no muestra la situación de hoy.
- Un departamento en rojo no significa que todos sus municipios lo estén.
- Los municipios con menos de 20 casos en el último año no se evalúan (gris en el mapa).
- Las acciones sugeridas las redactó el equipo; no son un protocolo oficial.

## Documentos

[Diseño](docs/arquitectura.md) · [Modelos](docs/modelos.md) ·
[Datos](docs/diccionario_de_datos.md) · [Fuentes](docs/fuentes.md) ·
[Definición inicial del proyecto](docs/DengueRuta-definicion-del-proyecto.md) ·
[Reparto del trabajo](docs/plan_equipo.md)

## Créditos

La estructura toma como guía
[davidvanegas2/dengue-pipeline](https://github.com/davidvanegas2/dengue-pipeline) (MIT).
Ver [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
