# Validación con 2026 del aviso por departamento

Generado por `python -m dengue_ruta.models.validacion_2026`.

- 74 predicciones (37 territorios, boletines 39 y 43 de 2026).
- Hubo brote en 35% de ellas.
- El modelo se entrenó con 2013-2024; los casos de lo que pasó salen del boletín 47.
- La regla de descartar el año más alto se eligió mirando la semana 46 de 2026.
- Cifras preliminares del INS.

## Total

| alternativa | casos | avisos | cumplidos | brotes | escapados | precision | sensibilidad | f1 | exactitud |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bosque | todos | 25 | 21 | 26 | 5 | 0.84 | 0.808 | 0.824 | 0.878 |
| sigue_en_brote | todos | 24 | 19 | 26 | 7 | 0.792 | 0.731 | 0.76 | 0.838 |
| cerca_del_limite | todos | 26 | 22 | 26 | 4 | 0.846 | 0.846 | 0.846 | 0.892 |
| bosque | no estaban en brote | 4 | 3 | 7 | 4 | 0.75 | 0.429 | 0.545 | 0.9 |
| sigue_en_brote | no estaban en brote | 0 | 0 | 7 | 7 | 0.0 | 0.0 | 0.0 | 0.86 |
| cerca_del_limite | no estaban en brote | 5 | 4 | 7 | 3 | 0.8 | 0.571 | 0.667 | 0.92 |

## Aviso con el boletín 39

| alternativa | casos | avisos | cumplidos | brotes | escapados | precision | sensibilidad | f1 | exactitud |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bosque | todos | 11 | 7 | 8 | 1 | 0.636 | 0.875 | 0.737 | 0.865 |
| sigue_en_brote | todos | 10 | 6 | 8 | 2 | 0.6 | 0.75 | 0.667 | 0.838 |
| cerca_del_limite | todos | 12 | 8 | 8 | 0 | 0.667 | 1.0 | 0.8 | 0.892 |
| bosque | no estaban en brote | 2 | 1 | 2 | 1 | 0.5 | 0.5 | 0.5 | 0.926 |
| sigue_en_brote | no estaban en brote | 0 | 0 | 2 | 2 | 0.0 | 0.0 | 0.0 | 0.926 |
| cerca_del_limite | no estaban en brote | 3 | 2 | 2 | 0 | 0.667 | 1.0 | 0.8 | 0.963 |

## Aviso con el boletín 43

| alternativa | casos | avisos | cumplidos | brotes | escapados | precision | sensibilidad | f1 | exactitud |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bosque | todos | 14 | 14 | 18 | 4 | 1.0 | 0.778 | 0.875 | 0.892 |
| sigue_en_brote | todos | 14 | 13 | 18 | 5 | 0.929 | 0.722 | 0.813 | 0.838 |
| cerca_del_limite | todos | 14 | 14 | 18 | 4 | 1.0 | 0.778 | 0.875 | 0.892 |
| bosque | no estaban en brote | 2 | 2 | 5 | 3 | 1.0 | 0.4 | 0.571 | 0.87 |
| sigue_en_brote | no estaban en brote | 0 | 0 | 5 | 5 | 0.0 | 0.0 | 0.0 | 0.783 |
| cerca_del_limite | no estaban en brote | 2 | 2 | 5 | 3 | 1.0 | 0.4 | 0.571 | 0.87 |

## Cuánto cambia con las correcciones del INS

Semanas 39-42, en los 37 territorios: 13013 casos en el boletín 43 y 10552 en el 47. El mismo aviso del boletín 39, comparado con la primera cifra:

| alternativa | casos | avisos | cumplidos | brotes | escapados | precision | sensibilidad | f1 | exactitud |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bosque | todos | 11 | 11 | 14 | 3 | 1.0 | 0.786 | 0.88 | 0.919 |
| sigue_en_brote | todos | 10 | 9 | 14 | 5 | 0.9 | 0.643 | 0.75 | 0.838 |
| cerca_del_limite | todos | 12 | 12 | 14 | 2 | 1.0 | 0.857 | 0.923 | 0.946 |
| bosque | no estaban en brote | 2 | 2 | 5 | 3 | 1.0 | 0.4 | 0.571 | 0.889 |
| sigue_en_brote | no estaban en brote | 0 | 0 | 5 | 5 | 0.0 | 0.0 | 0.0 | 0.815 |
| cerca_del_limite | no estaban en brote | 3 | 3 | 5 | 2 | 1.0 | 0.6 | 0.75 | 0.926 |

Las semanas 43-46 solo tienen todavía la primera cifra: su resultado puede cambiar.

## Dónde falló el modelo (cifras del boletín 47)

| boletin | entidad | probabilidad | casos_despues | limite | error |
| --- | --- | --- | --- | --- | --- |
| 39 | Chocó | 0.854 | 129 | 148 | aviso sin brote |
| 39 | Guaviare | 0.879 | 35 | 69 | aviso sin brote |
| 39 | Meta | 0.902 | 725 | 729 | aviso sin brote |
| 39 | Putumayo | 0.606 | 32 | 67 | aviso sin brote |
| 39 | Risaralda | 0.437 | 42 | 37 | brote sin aviso |
| 43 | Atlántico | 0.455 | 1262 | 1019 | brote sin aviso |
| 43 | Caldas | 0.313 | 63 | 42 | brote sin aviso |
| 43 | Santander | 0.306 | 1640 | 1578 | brote sin aviso |
| 43 | Sucre | 0.316 | 717 | 627 | brote sin aviso |
