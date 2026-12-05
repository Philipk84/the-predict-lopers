# DengueRuta · the-predict-lopers

Hackathon Loka × WIE ICESI 2026. **Alerta temprana de brotes de dengue en Colombia**: ayuda a una
secretaría de salud a decidir dónde actuar primero, estimando qué territorios superarán lo
esperado en las próximas 4 semanas.

> Prototipo de hackathon. No es un sistema oficial de vigilancia ni un dispositivo médico.

## Qué hace

La app tiene un inicio que explica qué es y lleva a cada tipo de usuario:

| Página | Para quién | Qué muestra |
| --- | --- | --- |
| **Riesgo en mi zona** | Personas | Mapa por **departamento** (con sus distritos, como Cali o Santa Marta) y ficha: predicción de diciembre de 2024 (última fecha con datos municipales) y lo que pasó después, sus municipios en esa misma fecha y qué hacer en casa |
| **Tengo dengue** | Personas con dengue ya diagnosticado | Árbol de decisión de gravedad (grupos A, B1, B2 y C de la OPS), recomendaciones y preaviso voluntario |
| **Próximas 4 semanas** | Secretarías de salud e IPS | Probabilidad de brote por **departamento y distrito** (37) para las 4 semanas siguientes al último boletín del INS usado (22 nov a 19 dic de 2026) |
| **Historial por municipio** | Secretarías de salud e IPS | Probabilidad por **municipio** en 2023 y 2024, y lo que pasó después |
| **Tablero de la IPS** | Personal de una IPS de Cali | Preavisos ordenados por grupo y pronóstico semanal de casos de Cali |

## Acceso del personal de salud

Las páginas **Próximas 4 semanas**, **Historial por municipio** y **Tablero de la IPS** solo
aparecen para personas con cuenta. El inicio, «Riesgo en mi zona» y «Tengo dengue» son públicos. Cada cuenta la crea quien administra la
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

**Por departamento** (página Hoy) la ventaja es muy pequeña: se cumple el 94 % de los avisos,
frente a 92 % de la regla simple, y detecta 91 % de los brotes frente a 92 %.

**Con 2026** (74 predicciones que el modelo no vio, boletines 39 y 43): se cumplieron 21 de 25
avisos y se detectaron 21 de 26 brotes. La regla simple logró 22 de 26 y 22 de 26: **en 2026 el
modelo no la superó**. Las cifras del INS aún cambian y mueven el resultado.

Comparación completa y dónde falla cada alternativa: [docs/modelos.md](docs/modelos.md).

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

```powershell
python -m dengue_ruta.extract.sivigila_municipios   # casos 2007-2024 y coordenadas
python -m dengue_ruta.models.brote                  # municipios: entrena y compara (unos 2 min)
python -m dengue_ruta.extract.limites               # contornos municipales
python -m dengue_ruta.datos.mapa                    # cruza contornos con códigos DIVIPOLA
python -m dengue_ruta.models.actual                 # departamentos: aviso actual
python -m dengue_ruta.models.validacion_2026        # departamentos: comparación con 2026
python -m dengue_ruta.models.experimento_clima      # municipios: probar clima y población
```

El último paso usa `data/raw/boletin/boletin_2026_se47_tabla13.csv`, que ya está en el
repositorio. Para volver a extraerlo, descargue el boletín de la semana 47 del INS y ejecute
`python -m dengue_ruta.extract.boletin RUTA_DEL_PDF` (necesita `pdftotext`, incluido en Git
para Windows).

### Reconstruir los datos clínicos y el pronóstico de Cali (el pronóstico sale en el tablero IPS)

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
app/                  Web (Streamlit): inicio, ingreso, riesgo en mi zona, tengo dengue,
                      próximas 4 semanas, historial y tablero IPS
.streamlit/           Tema de la app (colores y letras)
src/dengue_ruta/
  extract/            Descargas: casos por municipio, contornos, boletín, clima, cohorte
  datos/              Limpieza y variables: municipios, mapa, casos, clima, clinica, dengue
  models/             brote.py (municipios) · actual.py (departamentos) · forecast.py · clinical.py
  vista_mapa.py       Colores, nombres y contornos de las páginas de mapa
  acceso.py, sesion.py Cuentas del personal de salud y su sesión en la app
  triage.py, store.py Árbol de gravedad (guía OPS) y preavisos
sql/                  Transformaciones de las vistas Paciente e IPS
data/raw/             Fuentes descargadas + *.fuente.json (procedencia)
data/gold/            brote/ · actual/ y las tablas, métricas y reportes de lo demás
tests/                Chequeos de datos, modelos y páginas
```

## Fuentes

| Fuente | Uso |
| --- | --- |
| SIVIGILA (INS), datos.gov.co `4hyg-wa9d` y `wns8-p38i` | Casos semanales de dengue por municipio, 2007-2024 |
| Boletín Epidemiológico Semanal 47 de 2026 (INS), tabla 13 | Casos recientes por departamento |
| DIVIPOLA (DANE), datos.gov.co `gdxc-w37w` | Códigos, nombres y coordenadas |
| geoBoundaries ADM2 (límites DANE 2020, CC BY 4.0) | Contornos municipales |
| IDEAM y ERA5 por Open-Meteo | Clima del pronóstico de Cali |
| Cohorte de Malasia y SINAN de Brasil 2026 | Modelo A experimental |

Enlaces, citas y condiciones de uso: [docs/fuentes.md](docs/fuentes.md).

## Límites

- La alerta no usa clima ni población: se probaron y no mejoraron ([detalle](docs/modelos.md)).
- No hay datos de casos de 2025, y las cifras de 2026 son preliminares.
- La página Hoy es por departamento: no dice qué municipios dentro de él están en riesgo.
- Los municipios con menos de 20 casos en el último año no se evalúan (gris en el mapa).
- Las acciones sugeridas del mapa las redactó el equipo; no son un protocolo oficial.
- El árbol de gravedad sigue la guía de la OPS, con algunas decisiones del equipo, y no lo ha
  revisado personal de salud.
- Todavía no se ha comprobado lo que ocurra después del 21 de noviembre de 2026.

## Documentos

[Diseño](docs/arquitectura.md) · [Modelos](docs/modelos.md) ·
[Datos](docs/diccionario_de_datos.md) · [Fuentes](docs/fuentes.md) ·
[Definición inicial del proyecto](docs/DengueRuta-definicion-del-proyecto.md) ·
[Reparto del trabajo](docs/plan_equipo.md)

## Créditos

La estructura toma como guía
[davidvanegas2/dengue-pipeline](https://github.com/davidvanegas2/dengue-pipeline) (MIT).
Ver [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
