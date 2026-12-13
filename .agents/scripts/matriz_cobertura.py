"""Genera la matriz de cobertura territorial a partir del catálogo y de los registros oficiales.

Uso (desde la raíz del proyecto):
  python .agents/scripts/matriz_cobertura.py [--salida .agents/docs/cobertura.md]

La matriz distingue, por combinación, el análisis documental, la redacción, el control de plazos
y el seguimiento. Los estados de la matriz se corresponden con los del catálogo según
`MATRIX_STATES` de `motor/territories.py`. La existencia de un municipio o de una plantilla no
acredita cobertura.
"""

import argparse
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motor.constants import CABA, PBA, RESOURCES
from motor.territories import catalog

STATE = {"acreditado": "validada", "parcial": "en-prueba", "pendiente": "pendiente", "suspendido": "suspendida"}
YES, NO = "sí", "no"
# Nivel de evidencia para priorizar la ampliación mientras no haya datos de demanda registrados.
EVIDENCE_TIERS = (
    ("en-prueba", "Hay fuente oficial, pero dudosa o incompleta: falta resolver una contradicción o la sede."),
    ("pendiente con fuente", "El sitio oficial del municipio responde, pero no acredita la creación o la sede del juzgado."),
    ("pendiente sin fuente", "No se halló una fuente oficial o el sitio no respondió."),
)


def scope_state(module, authority, charge):
    for scope in module["alcances"]:
        if scope["autoridad"] == authority and charge in scope["conductas"]:
            return scope.get("estado", module["estado"]), scope.get("motivo", "")
    return "pendiente", "Sin alcance en el catálogo."


def presentation_summary(organ):
    """Canales acreditados del órgano y qué otros datos de presentación publica su fuente oficial."""
    channel = organ.get("presentacion", {})
    if not channel.get("canales"):
        return "sin canal acreditado"
    extra = [label for key, label in (("horarios", "horario"), ("requisitos", "requisitos"), ("adjuntos", "adjuntos"), ("constancia", "constancia")) if channel.get(key)]
    return f"{len(channel['canales'])} canal(es)" + (f"; {', '.join(extra)}" if extra else "; solo canal")


def province_rows(module):
    partidos = {item["id"]: item for item in module["_partidos"]["partidos"]}
    organs = module["_organos"]["organos"]
    provincial = {}
    for organ in organs:
        for partido in organ.get("partidos_asignados", []):
            provincial[partido] = organ["id"]
    charges = next(scope["conductas"] for scope in module["alcances"] if scope["autoridad"] == "faltas")
    rows = []
    for organ in (item for item in organs if item["autoridad"] == "faltas"):
        partido = partidos[organ["partido"]]
        suspended = organ.get("suspendidas", {})
        state = STATE[organ["estado"]]
        drafting = YES if state == "validada" else NO
        rows.append(
            {
                "partido": f"{partido['nombre']} ({partido['id']})",
                "organo": organ["nombre"],
                "estado": state if not suspended else f"{state}; suspendidas: {', '.join(sorted(suspended))}",
                "redaccion": drafting,
                "plazos": "feriados nacionales; sin asuetos municipales registrados" if drafting == YES else NO,
                "presentacion": presentation_summary(organ),
                "jait": provincial.get(partido["id"], "no publicado"),
                "fuente": (organ.get("fuentes") or [{}])[0].get("url", "") or organ.get("motivo", ""),
                "conductas": len(charges),
            }
        )
    return rows, charges


def expansion_priority(rows):
    """Órganos sin habilitar, ordenados por evidencia disponible. No hay datos de demanda que permitan otro orden."""
    tiers = {name: [] for name, _ in EVIDENCE_TIERS}
    for row in rows:
        state = row["estado"].split(";")[0]
        if state == "validada":
            continue
        if state == "en-prueba":
            tiers["en-prueba"].append(row)
        elif row["fuente"].startswith("http"):
            tiers["pendiente con fuente"].append(row)
        else:
            tiers["pendiente sin fuente"].append(row)
    return tiers


def render(modules):
    pba, city = modules[PBA], modules[CABA]
    rows, charges = province_rows(pba)
    count = Counter(row["estado"].split(";")[0] for row in rows)
    lines = [
        "# Matriz de cobertura territorial",
        "",
        f"Generada con `python .agents/scripts/matriz_cobertura.py`. Consulta de fuentes: {pba['_organos']['consulta']}. "
        f"Próxima revisión: {pba['_organos']['proxima_revision']}. Responsable: {pba['_organos']['responsable']}.",
        "",
        "La revisión es documental y la hizo el agente con fuentes oficiales, por decisión del titular (issue #39). No es un dictamen de un abogado matriculado. Solo se ofrece para redactar lo marcado como «validada». Lo demás admite análisis documental.",
        "",
        "## Correspondencia de estados",
        "",
        "| Matriz | Catálogo | Qué permite |",
        "|---|---|---|",
        "| validada | `validado` | Análisis, redacción, plazos con sus salvedades y seguimiento |",
        "| en-prueba | `parcial` | Solo análisis documental |",
        "| pendiente | `pendiente` | Solo análisis documental |",
        "| suspendida | `suspendido` | Solo análisis documental. Los expedientes previos siguen accesibles |",
        "| fuera-de-alcance | `pendiente`, con motivo | Solo análisis documental |",
        "",
        "## Ciudad Autónoma de Buenos Aires (`ar-c`, versión " + city["version"] + ")",
        "",
        "| Órgano | Trámite | Conducta | Estado | Análisis | Redacción | Plazos | Seguimiento | Canal | Motivo |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    channel = {item["id"]: item for item in city["_organos"]["organos"]}
    for scope in city["alcances"]:
        for charge in scope["conductas"]:
            state = scope.get("estado", city["estado"])
            matrix = {"validado": "validada", "parcial": "en-prueba"}.get(state, "fuera-de-alcance" if scope["autoridad"] == "pcyf" else state)
            ok = state == "validado"
            organ = channel[f"{scope['autoridad']}-caba"]
            lines.append(
                f"| {organ['nombre']} | {scope['procedimiento']} | {charge} | {matrix} | {YES} | {YES if ok else NO} | "
                f"{'fecha de control de 40 días corridos' if ok else NO} | {YES if ok else NO} | "
                f"{'audiencia virtual (Boti) o presencial' if ok else '—'} | {scope.get('motivo', '')} |"
            )
    lines += [
        "",
        "## Provincia de Buenos Aires (`ar-b`, versión " + pba["version"] + ")",
        "",
        f"Partidos reconocidos: {len(rows)} de 135, cotejados con el directorio provincial y la API Georef. "
        f"Órganos municipales: {count['validada']} validados, {count['en-prueba']} en prueba y {count['pendiente']} pendientes. "
        f"Conductas por órgano: {', '.join(charges)}. Ninguna cifra equivale a cobertura integral del territorio.",
        "",
        "### Juzgados Administrativos de Infracciones de Tránsito (provinciales)",
        "",
        "| Sede | Estado | Partidos asignados publicados | Canal | Fuente |",
        "|---|---|---|---|---|",
    ]
    for organ in (item for item in pba["_organos"]["organos"] if item["autoridad"] == "jait"):
        assigned = len(organ.get("partidos_asignados", []))
        lines.append(
            f"| {organ['id']} | {STATE[organ['estado']]} | {assigned or 'no publicados'} | presencial, postal (más de 60 km), web InfraccionesBA | {organ['fuentes'][0]['url']} |"
        )
    lines += [
        "",
        "### Justicia de Faltas por partido",
        "",
        "| Partido (INDEC) | Órgano | Estado | Redacción | Plazos | Presentación | JAIT de la zona | Fuente o motivo |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| {row['partido']} | {row['organo']} | {row['estado']} | {row['redaccion']} | {row['plazos']} | "
            f"{row['presentacion']} | {row['jait']} | {row['fuente']} |"
        )
    tiers = expansion_priority(rows)
    lines += [
        "",
        "### Prioridad de ampliación",
        "",
        "No hay datos de demanda registrados: el proyecto no guarda estadísticas de actas por partido y no se "
        "supone ninguna. Mientras falten, se amplía primero donde hay más evidencia oficial. Cuando haya datos, "
        "se ordena por cantidad de actas recibidas por partido en los últimos 90 días y, a igualdad, por este "
        "nivel de evidencia. Ningún orden habilita un órgano: cada uno se valida con su fuente.",
        "",
        "| Prioridad | Nivel de evidencia | Criterio | Partidos |",
        "|---|---|---|---|",
    ]
    for position, (name, criterion) in enumerate(EVIDENCE_TIERS, start=1):
        names = ", ".join(row["partido"].rsplit(" (", 1)[0] for row in tiers[name]) or "ninguno"
        lines.append(f"| {position} | {name} ({len(tiers[name])}) | {criterion} | {names} |")
    lines += [
        "",
        "## Exclusiones explícitas",
        "",
        "- Ciudad: velocidad queda **en prueba** por falta de una norma local de verificación de cinemómetros. La Justicia Penal, Contravencional y de Faltas está **fuera de alcance**.",
        "- Provincia: los partidos con órgano pendiente o en prueba solo admiten análisis documental hasta acreditar su Justicia de Faltas en una fuente oficial (DL 8751/77, art. 19).",
        "- Provincia: no hay ordenanzas municipales registradas como verificadas. Las defensas que dependan de una norma local se citan solo después del cotejo de `motor/ordenanzas.py`.",
        "- Provincia: los vencimientos municipales no incluyen asuetos locales, que no están registrados. Informarlos como salvedad.",
        "- Provincia: en cada juzgado solo se documentan los datos de presentación que publica una fuente oficial. Basta un canal acreditado para habilitar la redacción (decisión del titular del 13/12/2026). Donde la única fuente es la sede oficial, el canal es la presentación en esa sede (Ley 13.927, art. 35, inc. g). Requisitos, adjuntos y constancia se muestran solo donde se publican.",
        "",
    ]
    return "\n".join(lines)


def main(arguments=None):
    parser = argparse.ArgumentParser(description="Matriz de cobertura territorial.")
    parser.add_argument("--salida", type=Path, default=RESOURCES / "docs" / "cobertura.md")
    options = parser.parse_args(arguments)
    options.salida.write_text(render(catalog()), encoding="utf-8")
    print(f"Matriz escrita en {options.salida}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
