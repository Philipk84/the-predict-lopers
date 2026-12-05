"""Cuentas del personal de salud: quién puede entrar a las páginas para equipos de salud.

Una persona administradora comprueba primero en el ReTHUS (consulta pública del Ministerio de
Salud) que la persona esté registrada, y solo entonces le crea una cuenta. La cuenta tiene un
código que se muestra una sola vez; en el archivo solo queda su resumen (hash), no el código.

Uso:
    python -m dengue_ruta.acceso crear --documento 123456 --nombre "Ana Gómez" \\
        --institucion "Secretaría de Salud de Cali" --profesion "Enfermera" --verificado-rethus
    python -m dengue_ruta.acceso listar
    python -m dengue_ruta.acceso revocar --documento 123456

El archivo (data/acceso/personal_salud.json) no se sube al repositorio.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import re
import secrets
from collections.abc import Sequence
from datetime import datetime, timedelta
from pathlib import Path

from dengue_ruta.config import Paths

ALFABETO = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # sin letras que se confunden (I, L, O, 0, 1)
LARGO_CODIGO = 8
VUELTAS = 200_000
MAX_FALLOS = 5
BLOQUEO = timedelta(minutes=15)
ENV_RUTA = "DENGUE_RUTA_ACCESO"  # permite usar otro archivo (pruebas)


def ruta() -> Path:
    return Path(
        os.environ.get(ENV_RUTA) or Paths().root / "data" / "acceso" / "personal_salud.json"
    )


def limpiar_documento(texto: str) -> str:
    return re.sub(r"[^0-9A-Za-z]", "", texto).upper()


def limpiar_codigo(texto: str) -> str:
    return re.sub(r"[^0-9A-Za-z]", "", texto).upper()


def _clave(documento: str) -> str:
    return hashlib.sha256(limpiar_documento(documento).encode()).hexdigest()


def _resumen(codigo: str, sal: bytes) -> str:
    return hashlib.pbkdf2_hmac("sha256", limpiar_codigo(codigo).encode(), sal, VUELTAS).hex()


def _leer() -> dict:
    archivo = ruta()
    return json.loads(archivo.read_text(encoding="utf-8")) if archivo.is_file() else {}


def _guardar(cuentas: dict) -> None:
    archivo = ruta()
    archivo.parent.mkdir(parents=True, exist_ok=True)
    archivo.write_text(json.dumps(cuentas, ensure_ascii=False, indent=2), encoding="utf-8")


def crear(documento: str, nombre: str, institucion: str, profesion: str = "") -> str:
    """Crea (o reemplaza) la cuenta y devuelve el código, que no se vuelve a mostrar."""
    documento = limpiar_documento(documento)
    if len(documento) < 5:
        raise ValueError("El documento debe tener al menos 5 caracteres.")
    codigo = "".join(secrets.choice(ALFABETO) for _ in range(LARGO_CODIGO))
    sal = secrets.token_bytes(16)
    cuentas = _leer()
    cuentas[_clave(documento)] = {
        "nombre": nombre.strip(),
        "institucion": institucion.strip(),
        "profesion": profesion.strip(),
        "documento_final": documento[-3:],
        "sal": sal.hex(),
        "codigo": _resumen(codigo, sal),
        "verificado_rethus": datetime.now().date().isoformat(),
        "activa": True,
        "fallos": 0,
        "bloqueada_hasta": None,
    }
    _guardar(cuentas)
    return f"{codigo[:4]}-{codigo[4:]}"


def verificar(documento: str, codigo: str, ahora: datetime | None = None) -> dict | None:
    """Devuelve los datos de la persona si el documento y el código son correctos."""
    ahora = ahora or datetime.now()
    cuentas = _leer()
    clave = _clave(documento)
    cuenta = cuentas.get(clave)
    if cuenta is None or not cuenta["activa"]:
        return None
    if cuenta["bloqueada_hasta"] and ahora < datetime.fromisoformat(cuenta["bloqueada_hasta"]):
        return None
    bueno = hmac.compare_digest(_resumen(codigo, bytes.fromhex(cuenta["sal"])), cuenta["codigo"])
    if bueno:
        cuenta["fallos"], cuenta["bloqueada_hasta"] = 0, None
    else:
        cuenta["fallos"] += 1
        if cuenta["fallos"] >= MAX_FALLOS:
            cuenta["bloqueada_hasta"] = (ahora + BLOQUEO).isoformat()
            cuenta["fallos"] = 0
    _guardar(cuentas)
    if not bueno:
        return None
    return {k: cuenta[k] for k in ("nombre", "institucion", "profesion")}


def bloqueada(documento: str, ahora: datetime | None = None) -> bool:
    cuenta = _leer().get(_clave(documento))
    if not cuenta or not cuenta["bloqueada_hasta"]:
        return False
    return (ahora or datetime.now()) < datetime.fromisoformat(cuenta["bloqueada_hasta"])


def revocar(documento: str) -> bool:
    cuentas = _leer()
    cuenta = cuentas.get(_clave(documento))
    if cuenta is None:
        return False
    cuenta["activa"] = False
    _guardar(cuentas)
    return True


def listar() -> list[dict]:
    return [
        {k: c[k] for k in ("nombre", "institucion", "profesion", "documento_final", "activa")}
        | {"verificado_rethus": c["verificado_rethus"]}
        for c in _leer().values()
    ]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m dengue_ruta.acceso")
    sub = parser.add_subparsers(dest="orden", required=True)
    nueva = sub.add_parser("crear", help="Crea una cuenta y muestra su código.")
    nueva.add_argument("--documento", required=True)
    nueva.add_argument("--nombre", required=True)
    nueva.add_argument("--institucion", required=True)
    nueva.add_argument("--profesion", default="")
    nueva.add_argument(
        "--verificado-rethus",
        action="store_true",
        help="Confirma que ya consultó a la persona en el ReTHUS. Es obligatorio.",
    )
    quitar = sub.add_parser("revocar", help="Desactiva una cuenta.")
    quitar.add_argument("--documento", required=True)
    sub.add_parser("listar", help="Muestra las cuentas (sin códigos).")
    args = parser.parse_args(argv)

    if args.orden == "crear":
        if not args.verificado_rethus:
            parser.error(
                "Antes de crear la cuenta consulte el ReTHUS y agregue --verificado-rethus."
            )
        codigo = crear(args.documento, args.nombre, args.institucion, args.profesion)
        print(f"Cuenta creada para {args.nombre}. Entregue este código; no se vuelve a mostrar:")
        print(f"  {codigo}")
    elif args.orden == "revocar":
        print("Cuenta desactivada." if revocar(args.documento) else "No existe esa cuenta.")
    else:
        for c in listar():
            estado = "activa" if c["activa"] else "desactivada"
            print(
                f"{c['nombre']} · {c['institucion']} · {c['profesion']} · "
                f"doc. ***{c['documento_final']} · ReTHUS {c['verificado_rethus']} · {estado}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
