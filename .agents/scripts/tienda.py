"""Abrir la tienda privada de ensayo, sin pasarela real ni envío de correo externo."""

import argparse
from pathlib import Path

from commerce.site import Operations, Site, pilot_catalog
from commerce.store import Store
from motor.constants import PROGRAM
from motor.local_http import run
from motor.release import VERSION


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artefactos", type=Path)
    parser.add_argument("version")
    parser.add_argument("clave_publica")
    parser.add_argument("--operaciones", action="store_true")
    args = parser.parse_args()
    if not VERSION.fullmatch(args.version):
        parser.error("Indicá una versión X.Y.Z.")
    store = Store(
        PROGRAM / ".privado/tienda", pilot_catalog(), args.artefactos, args.clave_publica, args.version
    )
    run(Operations(store) if args.operaciones else Site(store))


if __name__ == "__main__":
    main()
