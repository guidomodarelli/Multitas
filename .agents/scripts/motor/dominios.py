"""Dominios oficiales admitidos para citar normas, separados por jurisdicción.

Una cita de otra jurisdicción no completa el vacío: cada territorio acepta los dominios
nacionales y los propios. Un territorio sin lista conocida solo admite los nacionales.
"""

from .constants import CABA, PBA

NATIONAL = (
    "servicios.infoleg.gob.ar",
    "www.infoleg.gob.ar",
    "infoleg.gob.ar",
    "www.argentina.gob.ar",
    "argentina.gob.ar",
    "www.inti.gob.ar",
    "inti.gob.ar",
    "sj.csjn.gov.ar",
)
PROVINCE = ("normas.gba.gob.ar", "juba.scba.gov.ar")
CITY = (
    "boletinoficial.buenosaires.gob.ar",
    "buenosaires.gob.ar",
    "www.buenosaires.gob.ar",
    "digesto.buenosaires.gob.ar",
    "documentosboletinoficial.buenosaires.gob.ar",
    "juristeca.jusbaires.gob.ar",
)
BY_TERRITORY = {PBA: NATIONAL + PROVINCE, CABA: NATIONAL + CITY}


def for_territory(territory):
    """Dominios de la jurisdicción. Los expedientes históricos sin territorio conservan la lista bonaerense."""
    if not territory:
        return BY_TERRITORY[PBA]
    return BY_TERRITORY.get(territory, NATIONAL)
