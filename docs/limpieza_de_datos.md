# Limpieza de los datos: qué se hizo y cómo verificarlo

Este documento cubre los datos que usa la página web (la alerta de brotes). Los datos del primer
enfoque (Cali, clima y clínica) tienen su propio reporte generado por código:
`data/gold/calidad_*.md`.

## Fuentes

| Dato | Origen | Archivo en el repositorio |
| --- | --- | --- |
| Casos 2007-2022 | SIVIGILA, datos.gov.co `4hyg-wa9d` (dengue 210 y grave 220) | `data/raw/municipios/dengue_municipios_2007_2022.csv` |
| Casos 2023-2024 | SIVIGILA, datos.gov.co `wns8-p38i` (210 y 220) | `dengue_municipios_2023_2024.csv` |
| Casos 2025 | Microdatos del Portal Sivigila (solo 210), descarga manual | `dengue_municipios_2025.csv` |
| Municipios | DIVIPOLA (DANE), datos.gov.co `gdxc-w37w` | `divipola.csv` |
| Contornos | geoBoundaries | `data/raw/mapa/` |

Cada archivo tiene al lado un `.fuente.json` con la dirección, la consulta y la fecha.

## Pasos, en orden

1. **Extraer** (`extract/sivigila_municipios.py`). Solo los eventos 210 y 220. Si la consulta
   llega al límite de filas, falla en vez de guardar datos cortados.
2. **Comparar las dos fuentes.** 2022 está en los dos conjuntos: ambos suman 67.031 casos
   (`cruce_2022.json`). Cada año se toma de un solo conjunto, para no contar dos veces.
3. **Preparar 2025** (`extract/microdatos.py`). El archivo trae un registro por persona: 120.564.
   Se omiten 281 de personas contagiadas en el exterior y se cuentan 120.283 casos por semana y
   municipio de ocurrencia. Los datos personales no entran al repositorio.
4. **Unificar códigos** (`datos/municipios.py`). El código de municipio se completa a 5 dígitos y
   se cruza con DIVIPOLA.
5. **Descartar** lo que no tiene municipio válido (tabla de abajo).
6. **Revisar** semanas fuera del calendario epidemiológico y registros duplicados. Si hay
   duplicados, el proceso se detiene.
7. **Armar la rejilla** municipio × semana. Dengue y dengue grave se suman. Una semana sin
   registro es 0 casos: SIVIGILA solo publica las semanas con casos.
8. **Calcular** el canal endémico (5 años anteriores), la regla de brote y las variables, que solo
   usan el pasado (una prueba lo comprueba).
9. **Filtrar para evaluar:** solo municipios con 20 o más casos en las últimas 52 semanas.
10. **Sumar departamentos** (`models/departamento.py`). Los distritos cuentan dentro de su
    departamento y Bogotá D.C. va aparte.

Los picos de casos **no se recortan ni se suavizan**: son los brotes que se quieren anticipar.

## Cuentas de casos

| Año | En el archivo crudo | Sin municipio válido | Usados |
| ---: | ---: | ---: | ---: |
| 2007 | 41.996 | 1.022 | 40.974 |
| 2008 | 37.085 | 593 | 36.492 |
| 2009 | 52.452 | 506 | 51.946 |
| 2010 | 156.977 | 1.723 | 155.254 |
| 2011 | 30.689 | 811 | 29.878 |
| 2012 | 53.879 | 390 | 53.489 |
| 2013 | 125.554 | 861 | 124.693 |
| 2014 | 107.975 | 736 | 107.239 |
| 2015 | 96.444 | 603 | 95.841 |
| 2016 | 101.016 | 1.040 | 99.976 |
| 2017 | 25.284 | 236 | 25.048 |
| 2018 | 44.171 | 667 | 43.504 |
| 2019 | 124.989 | 771 | 124.218 |
| 2020 | 77.281 | 204 | 77.077 |
| 2021 | 50.265 | 164 | 50.101 |
| 2022 | 67.031 | 295 | 66.736 |
| 2023 | 128.132 | 302 | 127.830 |
| 2024 | 312.643 | 489 | 312.154 |
| 2025 | 120.283 | 0 | 120.281 (2 de municipios nuevos) |
| **Total** | **1.754.146** | **11.413** | **1.742.731** |

De los 11.413 sin municipio válido:

- 7.009 tienen departamento pero no municipio (código terminado en `000`). Por eso tampoco suman
  en el departamento.
- 3.344 tienen códigos que empiezan por `01`, que interpretamos como otros países.
- 963 no tienen ningún dato de lugar (`00000`).
- 97 tienen un código que no está en DIVIPOLA: 94 de `27086` y 3 de `94663` (Mapiripana).

## Revisión de calidad

| Chequeo | Resultado |
| --- | --- |
| Valores vacíos en los archivos de casos | 0 |
| Conteos negativos o en cero | 0 |
| Semanas fuera del calendario | 0 |
| Registros duplicados (año, semana, evento, municipio) | 0 |
| Filas o consecutivos repetidos en los microdatos de 2025 | 0 |
| Diferencia entre los dos conjuntos en 2022 | 0 casos |
| `dengue_municipios_2025.csv` contra un nuevo conteo del archivo original | idéntico |

## Problemas encontrados

| Problema | Qué se hizo |
| --- | --- |
| Dos conjuntos de datos que se cruzan en 2022 | Comparar el año común y usar cada año de uno solo |
| Datos abiertos por municipio solo hasta 2024 | 2025 desde los microdatos; 2025 no se usa para entrenar ni elegir |
| 2025 trae municipios sin historia | Se excluyen, para no cambiar las variables con las que se entrenó |
| Casos sin municipio | Se descartan y se cuentan |
| Distritos que aparecían como departamentos | Se suman a su departamento |
| Contornos sin código DIVIPOLA | Cruce por nombre y ubicación: 1.121 de 1.122 |
| Mapiripana sin contorno propio válido | Se une a Barrancominas en el mapa |

## Lo que queda sin resolver

- **Belén de Bajirá cambió de código.** Aparece como `27086` hasta 2023 y como `27493`
  (Nuevo Belén de Bajirá) desde 2024. Los 94 casos del código viejo se descartan y el municipio
  nuevo queda sin historia: su límite sale casi en cero y marca brotes con pocos casos. Afecta a
  1 de 1.078 municipios (78 de 82.274 filas de 2023-2025). La corrección es traducir `27086` a
  `27493` y volver a entrenar.
- **2025 no incluye dengue grave (220)**, cerca del 1 % de los casos.
- **2025 no se pudo comparar con datos.gov.co** (no hay un año común). Hasta la semana 47 suma
  unos 109.600 casos; el boletín 47 de 2026 del INS informa 116.392 (210 y 220), cerca de 6 % más.
- Los casos son **notificados**: incluyen confirmados y probables (en 2025: 85.842 confirmados
  por laboratorio, 4.648 por nexo y 30.074 probables) y no los que nunca llegaron a consulta.

## Cómo repetirlo y verificarlo

```powershell
dengue-ruta alerta
pytest tests/test_limpieza.py tests/test_microdatos.py
```

El primer comando rehace las tablas y deja las cuentas en `data/gold/brote/informe_brote.md`.
`tests/test_limpieza.py` comprueba que los archivos crudos sean válidos, que cada caso quede usado
o contado como descartado y que los dos conjuntos coincidan en 2022. El 5 de diciembre de 2026 se
volvió a correr el modelado y las tablas salieron iguales.
