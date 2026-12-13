"""Expediente sintético para integraciones sin datos de personas reales."""

import json
from pathlib import Path

import soporte  # noqa: F401  Inicializa la ruta compartida de los controles.
from motor.storage import digest

ACT = "00-000-00000001-0"
CASE = "jait-demo/ejemplo-ana/" + ACT
SOURCE = "https://normas.gba.gob.ar/documentos/62v1DFL6.html#:~:text=ART%C3%8DCULO%2028."
FIELDS = dict(
    esquema="1",
    alcance="descargo",
    estado="en-preparacion",
    etapa="revision",
    acta=ACT,
    titular="Ana Ejemplo",
    dominio="ZZ000ZZ",
    juzgado="Juzgado Demo",
    fecha_hecho="2026-10-01",
    territorio="ar-b",
    tipo_infraccion="otra",
    autoridad="jait",
    emisor="Emisor ficticio, Provincia de Buenos Aires",
    sede="jait-la-plata",
    documento_competencia="aviso.txt",
    pagina_competencia="1",
    evidencia_competencia="Juzgado Demo",
)
SECTIONS = ("I", "II", "III", "IV", "V", "VI", "VIII", "IX")


def write_analysis(folder, review, fields=None):
    header = "\n".join(f"{key}: {value}" for key, value in (fields or FIELDS).items())
    (folder / "analisis.md").write_text(
        f"---\n{header}\n---\n## Fuentes normativas verificadas\n\n| Norma | Artículos | Fuente oficial |\n"
        f"|---|---|---|\n| Ley de ejemplo | 28 | {SOURCE} |\n\n"
        f"```revision\n{json.dumps(review, ensure_ascii=False)}\n```\n",
        encoding="utf-8",
    )


def create_case(root):
    folder = Path(root) / "juzgados" / CASE
    folder.mkdir(parents=True)
    original = folder / "aviso.txt"
    original.write_text(f"Ejercicio con acta {ACT} · Juzgado Demo", encoding="utf-8")
    path = folder / "descargo.md"
    sections = "\n\n".join(f"## {number}. SECCIÓN DE PRUEBA\n\nTexto sintético." for number in SECTIONS)
    path.write_text(
        f"""SEÑOR JUEZ ADMINISTRATIVO DE INFRACCIONES DE TRÁNSITO
PROVINCIA DE BUENOS AIRES – JURISDICCIÓN DEMO

**S/D**

Por la presente, yo, Ana Ejemplo, DNI N° 0, con domicilio real en Calle Ficticia, por derecho propio, en la causa de referencia a acta de infracción número {ACT}, ante el Juzgado Demo me presento y digo:

{sections}

El registro del 01/10/2026 menciona ZZ000ZZ. [Referencia de prueba]({SOURCE}).

## X. PETITORIO

1. Solicito que se examine el planteo formulado.

A la espera de una resolución favorable a lo solicitado.
Saludo a Ud. Atentamente
""",
        encoding="utf-8",
    )
    review = {
        "huella": digest(path),
        "documentos": {original.name: digest(original)},
        "cotejo": {field: FIELDS[field] for field in ("acta", "titular", "dominio", "juzgado", "fecha_hecho")},
        "pedidos": [
            {"tipo": "principal", "seccion": "II", "defensa": "prueba", "fundamento": "Prueba sintética"}
        ],
        "fuentes": [
            dict(
                norma="Ejemplo",
                articulo="28",
                cuerpo="principal",
                version="ejemplo",
                consulta="2026-10-02",
                url=SOURCE,
                texto="Pasaje sintético",
                criterio="Prueba",
            )
        ],
        "defensas": [
            dict(
                id="prueba",
                cargo="otra",
                hecho="ejemplo",
                pagina=1,
                prueba="aviso",
                objecion="lectura alternativa",
                solidez="media",
                decision="incluir",
                motivo="recorrido de prueba",
                seccion="II",
                fuente=SOURCE,
            )
        ],
        "observaciones": [],
        "conclusion": "Recorrido de prueba",
    }
    write_analysis(folder, review)
    return path, review
