"""Genera y coteja el registro de los 135 partidos bonaerenses con fuentes oficiales.

Fuentes:
  - Directorio provincial de municipios: https://www.gba.gob.ar/municipios/
  - API oficial Georef (datos.gob.ar): departamentos y localidades de la provincia 06.

Uso (desde la raíz del proyecto):
  python .agents/scripts/registro_partidos.py --verificar   # coteja el registro con las fuentes (no escribe)
  python .agents/scripts/registro_partidos.py --generar     # regenera territorios/ar-b/partidos.json

Sale con 0 si el registro coincide, 1 si hay diferencias y 2 si una fuente no respondió.
"""

import argparse
import json
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motor.constants import RESOURCES
from motor.municipios import EXPECTED_PARTIDOS, REGISTRY, normalize
from motor.storage import inside, read_json, write_json

DIRECTORY_URL = "https://www.gba.gob.ar/municipios/"
GEOREF = "https://apis.datos.gob.ar/georef/api/"
DEPARTMENTS_URL = GEOREF + "departamentos?provincia=06&max=200&campos=id,nombre"
LOCALITIES_URL = GEOREF + "localidades?provincia=06&max=5000&campos=id,nombre,departamento.id"
TIMEOUT_SECONDS = 30
USER_AGENT = "Mozilla/5.0 (registro-partidos)"
# Nombres del directorio provincial que difieren del nombre oficial de Georef.
DIRECTORY_EQUIVALENTS = {
    "Coronel Rosales": "Coronel de Marina Leonardo Rosales",
    "General Madariaga": "General Juan Madariaga",
    "Nueve de Julio": "9 de Julio",
    "Veinticinco de Mayo": "25 de Mayo",
}
# Variantes usadas en actas, notificaciones o carpetas, verificadas como el mismo partido.
EXTRA_VARIANTS = {
    "La Matanza": ["Matanza"],
    "General Pueyrredón": ["Gral. Pueyrredón", "General Pueyrredon"],
    "Brandsen": ["Coronel Brandsen"],
    "General La Madrid": ["General Lamadrid", "Lamadrid"],
    "Tres de Febrero": ["3 de Febrero"],
    "Leandro N. Alem": ["Leandro Alem"],
}
CARD = re.compile(r"title=\"([^\"]+)\"[^<]*<input[^>]*openCity\(event, '([^']+)'")


def download(url):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return response.read().decode("utf-8", errors="replace")


def parse_directory(html):
    """Nombre y sitio oficial de cada municipio del carrusel «Todos» del directorio provincial."""
    start = html.find('id="esquinatodos"')
    if start < 0:
        raise ValueError("El directorio provincial cambió de formato: falta el listado completo.")
    cards = CARD.findall(html[start: html.find("owl-carousel", start + 50)])
    entries = []
    for name, anchor in cards:
        panel = html[html.find(f'id="{anchor}"'):]
        site = re.search(r'<a href="([^"]+)"', panel[:1500])
        entries.append({"nombre": name.strip(), "sitio": site[1].strip() if site else ""})
    return entries


def slug(name):
    return normalize(name).replace(" ", "-")


def build(directory, departments, localities, consulted):
    """Unir ambas fuentes y fallar ante omisiones, duplicados o nombres sin equivalente."""
    by_name = {normalize(item["nombre"]): item for item in departments}
    if len(by_name) != len(departments):
        raise ValueError("Georef devolvió departamentos repetidos.")
    partidos, seen = [], set()
    for entry in directory:
        official = DIRECTORY_EQUIVALENTS.get(entry["nombre"], entry["nombre"])
        department = by_name.get(normalize(official))
        if not department:
            raise ValueError(f"Sin equivalente oficial en Georef: {entry['nombre']}.")
        if department["id"] in seen:
            raise ValueError(f"Partido repetido en el directorio: {entry['nombre']}.")
        seen.add(department["id"])
        names = {department["nombre"], entry["nombre"]}
        variants = sorted(
            {*EXTRA_VARIANTS.get(department["nombre"], []), *names} - {department["nombre"]}, key=normalize
        )
        towns = sorted(
            {item["nombre"] for item in localities if item["departamento"]["id"] == department["id"]}, key=normalize
        )
        partidos.append(
            {
                "id": department["id"],
                "slug": slug(department["nombre"]),
                "nombre": department["nombre"],
                "nombre_directorio": entry["nombre"],
                "variantes": variants,
                "sitio_oficial": entry["sitio"],
                "localidades": towns,
            }
        )
    if len(partidos) != EXPECTED_PARTIDOS or seen != {item["id"] for item in departments}:
        raise ValueError(f"Se esperaban {EXPECTED_PARTIDOS} partidos en ambas fuentes, sin omisiones.")
    partidos.sort(key=lambda item: item["id"])
    return {
        "esquema": 1,
        "consulta": consulted,
        "fuentes": [
            {"organismo": "Gobierno de la Provincia de Buenos Aires", "titulo": "Municipios", "url": DIRECTORY_URL},
            {"organismo": "Datos Argentina, API Georef", "titulo": "Departamentos de la provincia 06", "url": DEPARTMENTS_URL},
            {"organismo": "Datos Argentina, API Georef", "titulo": "Localidades de la provincia 06", "url": LOCALITIES_URL},
        ],
        "criterio": (
            "El partido se reconoce por nombre o variante. Una localidad solo lo vincula como dato territorial "
            "y nunca acredita la autoridad de juzgamiento."
        ),
        "ambiguedades": ambiguities(partidos),
        "partidos": partidos,
    }


def ambiguities(partidos):
    """Localidades repetidas entre partidos o con el nombre de otro partido."""
    owners = {}
    for item in partidos:
        for town in item["localidades"]:
            owners.setdefault(normalize(town), {"nombre": town, "partidos": set()})["partidos"].add(item["id"])
    names = {normalize(item["nombre"]): item["id"] for item in partidos}
    found = []
    for key, value in sorted(owners.items()):
        related = set(value["partidos"])
        if key in names:
            related.add(names[key])
        if len(related) > 1:
            found.append({"nombre": value["nombre"], "partidos": sorted(related)})
    return found


def current_sources():
    directory = parse_directory(download(DIRECTORY_URL))
    departments = json.loads(download(DEPARTMENTS_URL))["departamentos"]
    localities = json.loads(download(LOCALITIES_URL))["localidades"]
    return build(directory, departments, localities, date.today().isoformat())


def differences(stored, fresh):
    """Diferencias de identidad, nombres y localidades entre el registro guardado y las fuentes."""
    old = {item["id"]: item for item in stored["partidos"]}
    new = {item["id"]: item for item in fresh["partidos"]}
    found = [f"Falta en el registro: {new[key]['nombre']}." for key in sorted(new.keys() - old.keys())]
    found += [f"Ya no figura en las fuentes: {old[key]['nombre']}." for key in sorted(old.keys() - new.keys())]
    for key in sorted(old.keys() & new.keys()):
        for name in ("nombre", "nombre_directorio", "localidades"):
            if old[key][name] != new[key][name]:
                found.append(f"Cambió {name} de {old[key]['nombre']}.")
    return found


def main(arguments=None):
    parser = argparse.ArgumentParser(description="Registro oficial de partidos bonaerenses.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verificar", action="store_true")
    mode.add_argument("--generar", action="store_true")
    options = parser.parse_args(arguments)
    try:
        fresh = current_sources()
    except (OSError, ValueError, KeyError) as error:
        print(f"registro_partidos: fuente oficial inaccesible o con otro formato ({error}).", file=sys.stderr)
        return 2
    path = inside(RESOURCES, REGISTRY)
    if options.generar:
        write_json(path, fresh)
        print(f"Registro generado: {len(fresh['partidos'])} partidos, consulta {fresh['consulta']}.")
        return 0
    found = differences(read_json(path), fresh)
    for item in found:
        print(f"- {item}")
    print("El registro coincide con las fuentes oficiales." if not found else f"{len(found)} diferencia(s).")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
