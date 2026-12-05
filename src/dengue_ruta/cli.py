"""Línea de comandos: dengue-ruta {download,run,alerta,forecast,clinical}."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from dengue_ruta import pipeline
from dengue_ruta.config import Paths
from dengue_ruta.extract import cohort, era5, ideam, sivigila
from dengue_ruta.quality import has_errors

SOURCES = ("sivigila", "era5", "ideam", "cohort")


def alerta_pasos(paths: Paths, descargar: bool = False) -> list[tuple[str, object]]:
    """Pasos de la alerta de brotes, en orden: (nombre, función sin argumentos)."""
    from dengue_ruta.datos import mapa, mapa_ligero
    from dengue_ruta.extract import limites, sivigila_municipios
    from dengue_ruta.models import brote, departamento

    pasos = []
    if descargar:
        pasos += [
            ("casos por municipio y DIVIPOLA",
             lambda: sivigila_municipios.download(paths.raw / "municipios")),
            ("contornos municipales",
             lambda: limites.download(paths.raw / "mapa" / "municipios_geoboundaries.geojson")),
        ]  # fmt: skip
    pasos += [
        ("modelo por municipio", lambda: brote.run(paths)["elegido"]),
        ("cruce de contornos con DIVIPOLA", lambda: mapa.build(paths)),
        ("contornos ligeros del mapa", lambda: mapa_ligero.build(paths)),
        ("modelo por departamento", lambda: departamento.run(paths)["por_nivel"]),
    ]
    return pasos


def alerta(paths: Paths, descargar: bool = False) -> int:
    for nombre, paso in alerta_pasos(paths, descargar):
        print(f"== {nombre}", flush=True)
        try:
            print(f"  {paso()}")
        except ModuleNotFoundError as error:
            if error.name != "shapely":
                raise
            print("  se omite: falta shapely (pip install -e .[mapa]); queda el archivo actual")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="dengue-ruta")
    sub = parser.add_subparsers(dest="command", required=True)
    download = sub.add_parser("download", help="Descarga una o varias fuentes.")
    download.add_argument("sources", nargs="+", choices=SOURCES)
    run = sub.add_parser("run", help="Construye las tablas oro y sus reportes.")
    run.add_argument("part", nargs="?", default="todo", choices=("todo", *pipeline.PARTS))
    alerta_cmd = sub.add_parser(
        "alerta", help="Reconstruye la alerta de brotes (municipios, mapa y departamentos)."
    )
    alerta_cmd.add_argument(
        "--descargar", action="store_true", help="Vuelve a bajar casos, DIVIPOLA y contornos."
    )
    sub.add_parser("forecast", help="Compara los modelos de pronóstico (Modelo B).")
    sub.add_parser("clinical", help="Compara los modelos clínicos (Modelo A).")
    args = parser.parse_args(argv)
    paths = Paths()

    if args.command == "download":
        actions = {
            "sivigila": lambda: sivigila.download(paths.sivigila),
            "era5": lambda: era5.download(paths.era5),
            "ideam": lambda: ideam.download(paths.ideam),
            "cohort": lambda: cohort.download(paths.clinica),
        }
        for source in args.sources:
            print(f"{source}: {actions[source]()}")
        return 0
    if args.command == "run":
        results = pipeline.run(paths, args.part)
        for name, checks in results.items():
            print(f"== {name}")
            for check in checks:
                print(f"  {check}")
        return int(any(has_errors(checks) for checks in results.values()))

    if args.command == "alerta":
        return alerta(paths, args.descargar)

    if args.command == "clinical":
        from dengue_ruta.models import clinical

        summary = clinical.run(paths.gold)
        print("Modelo seleccionado:", summary["modelo_seleccionado"])
        for name, values in summary["prueba"].items():
            print(f"  {name}: {values}")
        return 0

    from dengue_ruta.models import forecast

    summary = forecast.run(paths.gold)
    print("Modelo seleccionado:", summary["modelo_seleccionado"])
    for name, values in summary["prueba_2024"].items():
        print(f"  {name}: {values}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
