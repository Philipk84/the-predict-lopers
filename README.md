# DengueRuta · the-predict-lopers

Hackathon Loka × WIE ICESI 2026. Aplicación web que orienta a personas adultas con síntomas
compatibles con dengue y ayuda a una IPS de Cali a prepararse: preavisos voluntarios de las
próximas horas y pronóstico semanal de casos notificados.

> Demostración con casos ficticios. No es un dispositivo médico ni reemplaza una valoración.

Definición completa: [docs/DengueRuta-definicion-del-proyecto.md](docs/DengueRuta-definicion-del-proyecto.md) ·
Reparto del trabajo: [docs/plan_equipo.md](docs/plan_equipo.md) ·
Diseño: [docs/arquitectura.md](docs/arquitectura.md)

## Cómo ejecutarlo (Windows, PowerShell, Python 3.11+)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
dengue-ruta download sivigila era5 ideam cohort   # IDEAM tarda varios minutos
dengue-ruta run                            # todo; o: run casos | clima | clinica | union
dengue-ruta forecast                       # compara los modelos y guarda métricas
streamlit run app/streamlit_app.py
pytest
```

En macOS o Linux active el entorno con `source .venv/bin/activate`.

## Estructura

```text
app/                  Web (Streamlit): inicio, paciente, IPS
src/dengue_ruta/
  extract/            Descargas: SIVIGILA, IDEAM, ERA5, cohorte clínica
  datos/              Una parte por persona: casos, clima, clinica; y union
  warehouse.py        DuckDB (bronze / silver / gold)
  pipeline.py         Orquestación · quality.py chequeos y reportes
  models/             forecast.py (Modelo B) · clinical.py (Modelo A, pendiente)
  triage.py           Reglas de orientación y señales de alarma
  store.py            Preavisos en SQLite
sql/                  macros, casos/, clima/, clinica/, union/
data/raw/             Fuentes descargadas + *.fuente.json (procedencia)
data/gold/            Tablas oro, pronósticos, métricas y reportes de calidad
tests/                Reglas, preavisos, unión semanal, pronóstico y páginas
```

## Fuentes

| Fuente | Uso |
| --- | --- |
| SIVIGILA (INS), datos.gov.co `wns8-p38i` | Casos semanales de dengue, Cali (`76001`, evento `210`) |
| IDEAM, datos.gov.co `s54a-sgyg` y `sbwg-7ju4` | Lluvia y temperatura observadas (complemento, con huecos) |
| ERA5 por Open-Meteo | Clima sin huecos para el modelo |
| Cohorte de Malasia (Ngim et al.) | Modelo A experimental |

Enlaces a los datos originales, citas y condiciones de uso: [docs/fuentes.md](docs/fuentes.md).

## Créditos

La estructura toma como guía
[davidvanegas2/dengue-pipeline](https://github.com/davidvanegas2/dengue-pipeline) (MIT).
Ver [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
