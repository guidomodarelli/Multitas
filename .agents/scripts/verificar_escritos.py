"""Verifica que los descargos cumplan la regla .agents/rules/redaccion-escrito.md.

Controla en cada juzgados/<juzgado>/<persona>/<acta>/descargo.md:
  - Encabezado: fórmula "en la causa de referencia a acta de infracción número <acta>" con el
    número de la carpeta, destinatario y jurisdicción, S/D en negrita, "Por la presente, yo," y "me presento y digo", sin domicilio procesal, electrónico ni patrocinio, y sin [COMPLETAR].
  - Estructura: secciones I a X (la VII es opcional; la VIII puede omitirse por autorización
    expresa del usuario registrada en el bloque inicial de seguimiento del análisis).
  - Cierre: las dos líneas obligatorias después del petitorio; el escrito termina ahí, sin anexo de
    normativa, tabla de fuentes, "Proveer de conformidad", "SERÁ JUSTICIA", línea de firma ni bloque de DNI.
  - Citas: ningún [VERIFICAR].
  - Links: dominios oficiales; fragmentos #:~:text= que son solo encabezados (cortos y sin rangos); cada
    norma enlazada figura en la tabla "Fuentes normativas verificadas" del analisis.md de la misma carpeta.
Informa los [COMPLETAR] que quedan fuera del encabezado (no es un error).

Uso (desde la raíz del proyecto, con cualquier Python 3.10 o superior):
  python .agents/scripts/verificar_escritos.py [descargo.md ...]
Sin argumentos revisa todos los descargos de juzgados/. Sale con 1 si algún escrito no cumple.
"""
import argparse
import sys
from pathlib import Path

from motor.constants import CONTRACT_KEYS, ANALYSIS, BRIEF as DESCARGO_FILE_NAME, PROGRAM as PROJECT_ROOT
from motor.pba import check_descargo as check_pba
from motor.review import Finding, delivery_findings, export_warnings
from motor.storage import read_front_matter, workspace
from motor.territories import case_domains, catalog, select



def validators():
    """Validador de forma por módulo. La selección es explícita: un módulo sin entrada no se controla."""
    from motor.caba import check_descargo as check_caba
    from motor.constants import CABA, PBA

    return {PBA: check_pba, CABA: check_caba}


def formal_check(path):
    """Los escritos anteriores al contrato territorial conservan su control original."""
    analysis = path.with_name(ANALYSIS)
    fields = read_front_matter(analysis) if analysis.is_file() else {}
    if CONTRACT_KEYS & fields.keys() or (PROJECT_ROOT / "instalacion.json").exists():
        modules = catalog()
        decision = select(modules, fields)
        if not decision.available:
            return [decision.reason], []
        validator = validators().get(decision.module)
        if not validator:
            return ["Falta el validador de escritos para el territorio elegido."], []
        return validator(path, case_domains(modules, fields))
    return check_pba(path)


def check_descargo(path, delivery=False):
    path = path.resolve()
    if not path.is_file():
        return ["No se encontró el escrito solicitado."], []
    problems, notices = formal_check(path)
    notices.extend(export_warnings(path))
    if delivery:
        problems = [str(Finding(problem.split("https://")[0].split("http://")[0], "forma",
                                DESCARGO_FILE_NAME, "Revisar la regla de redacción.")) for problem in problems]
        problems.extend(map(str, delivery_findings(path)))
    return problems, notices


def main(arguments):
    parser = argparse.ArgumentParser(description="Control de borrador o entrega del descargo.")
    parser.add_argument("--entrega", action="store_true")
    parser.add_argument("paths", nargs="*")
    options = parser.parse_args(arguments)
    if options.entrega and len(options.paths) != 1:
        parser.error("Para la entrega indicá un único descargo.md.")
    arguments = options.paths
    paths = [Path(argument).resolve() for argument in arguments] or sorted(workspace().cases.glob(f"*/*/*/{DESCARGO_FILE_NAME}"))
    failed = False
    for path in paths:
        problems, notices = check_descargo(path, delivery=options.entrega)
        relative = path.relative_to(PROJECT_ROOT) if path.is_relative_to(PROJECT_ROOT) and not options.entrega else path.name
        status = "OK" if not problems else "NO CUMPLE"
        print(f"{status}: {relative}")
        for problem in problems:
            print(f"  - {problem}")
        for notice in notices:
            print(f"  · {notice}")
        failed = failed or bool(problems)
    if not paths:
        print("No hay descargos para verificar.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
