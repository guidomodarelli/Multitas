"""Reconocimiento de partidos bonaerenses sin adjudicar competencia por el nombre del lugar.

El registro `territorios/ar-b/partidos.json` reúne los 135 partidos del directorio oficial
provincial con su código INDEC, variantes y localidades. Reconocer un partido solo identifica
el territorio: la autoridad de juzgamiento surge del acta, de la notificación y del registro de
órganos (`organos.json`), nunca de la localidad o del domicilio.
"""

import re
import unicodedata
from dataclasses import dataclass, field

from .constants import RESOURCES
from .storage import inside, read_json

REGISTRY = "territorios/ar-b/partidos.json"
EXPECTED_PARTIDOS = 135
RECOGNIZED = "partido"
BY_LOCALITY = "localidad"
AMBIGUOUS = "ambiguo"
UNKNOWN = "desconocido"
# Abreviaturas habituales en actas y notificaciones. Se expanden antes de comparar.
ABBREVIATIONS = {
    "gral": "general",
    "cnel": "coronel",
    "pte": "presidente",
    "tte": "teniente",
    "nro": "",
    "n": "",
}
# Prefijos que no forman parte del nombre del partido.
PREFIXES = ("municipalidad de ", "municipio de ", "partido de ", "partido ")
NUMBER_WORDS = {"9": "nueve", "25": "veinticinco"}


def normalize(name):
    """Minúsculas sin tildes, signos ni abreviaturas, con un espacio entre palabras."""
    text = unicodedata.normalize("NFKD", str(name or "")).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"[^a-z0-9]+", " ", text).strip()
    for prefix in PREFIXES:
        if text.startswith(prefix):
            text = text[len(prefix):]
    words = [ABBREVIATIONS.get(word, word) for word in text.split()]
    words = [NUMBER_WORDS.get(word, word) for word in words if word]
    return " ".join(words)


@dataclass(frozen=True)
class Resolution:
    """Resultado de reconocer un nombre de lugar."""

    kind: str
    partidos: tuple = ()
    reason: str = ""
    names: tuple = field(default=())

    @property
    def partido(self):
        return self.partidos[0] if len(self.partidos) == 1 else ""


def registry(resources=RESOURCES):
    """Leer y validar el registro de partidos."""
    return validate(read_json(inside(resources, REGISTRY)))


def _indexes(document):
    by_name, by_locality, labels = {}, {}, {}
    for item in document["partidos"]:
        labels[item["id"]] = item["nombre"]
        for variant in (item["nombre"], item["nombre_directorio"], *item.get("variantes", [])):
            by_name[normalize(variant)] = item["id"]
        for locality in item.get("localidades", []):
            by_locality.setdefault(normalize(locality), set()).add(item["id"])
    return by_name, by_locality, labels


def resolve(document, name, partido_only=False):
    """Reconocer un partido por su nombre o variante, o vincularlo por una localidad única.

    Una localidad identifica el partido solo como dato territorial. Nunca acredita la autoridad.
    Con `partido_only`, el nombre proviene de una fuente que designa partidos (una norma de
    competencia o un listado de municipios) y no se compara con localidades.
    """
    key = normalize(name)
    if not key:
        return Resolution(UNKNOWN, reason="No se indicó el partido.")
    by_name, by_locality, labels = _indexes(document)
    localities = set() if partido_only else by_locality.get(key, set())
    if key in by_name:
        identifier = by_name[key]
        others = tuple(sorted(localities - {identifier}))
        if others:
            names = tuple(labels[item] for item in (identifier, *others))
            return Resolution(
                AMBIGUOUS,
                (identifier, *others),
                "El nombre coincide con un partido y con localidades de otros partidos.",
                names,
            )
        return Resolution(RECOGNIZED, (identifier,), "Partido reconocido en el directorio oficial.", (labels[identifier],))
    if len(localities) == 1:
        identifier = next(iter(localities))
        return Resolution(
            BY_LOCALITY,
            (identifier,),
            f"Localidad del partido de {labels[identifier]}. No acredita la autoridad de juzgamiento.",
            (labels[identifier],),
        )
    if partido_only:
        return Resolution(UNKNOWN, reason="No figura entre los 135 partidos.")
    if localities:
        ordered = tuple(sorted(localities))
        return Resolution(
            AMBIGUOUS,
            ordered,
            "La localidad existe en varios partidos.",
            tuple(labels[item] for item in ordered),
        )
    return Resolution(UNKNOWN, reason="No figura entre los 135 partidos ni sus localidades oficiales.")


def validate(document):
    """Exigir los 135 partidos una sola vez y variantes que no se crucen entre partidos."""
    partidos = document.get("partidos", [])
    identifiers = [item["id"] for item in partidos]
    if len(partidos) != EXPECTED_PARTIDOS or len(set(identifiers)) != EXPECTED_PARTIDOS:
        raise ValueError("El registro de partidos no coincide con los 135 del directorio oficial.")
    names = {}
    for item in partidos:
        for variant in (item["nombre"], item["nombre_directorio"], *item.get("variantes", [])):
            if names.setdefault(normalize(variant), item["id"]) != item["id"]:
                raise ValueError(f"Variante repetida entre partidos: {variant}.")
    return document
