"""Lista los casos activos ordenados por vencimiento, para no presentar fuera de plazo.

Lee los datos de seguimiento del encabezado de cada juzgados/<juzgado>/<persona>/<acta>/analisis.md
(bloque entre líneas "---" al comienzo del archivo; ver .agents/rules/organizacion-casos.md):

  ---
  estado: en-preparacion            # en-preparacion | presentado | resuelto | archivado
  tipo_infraccion: semaforo         # velocidad | semaforo | otra
  fecha_hecho: 2026-07-02
  fecha_notificacion:               # vacío si no consta o no es fehaciente
  vencimiento_pago_voluntario:
  vencimiento_descargo: 2026-10-13
  observaciones: texto libre
  ---

Uso (desde la raíz del proyecto, con cualquier Python 3.10 o superior):
  python .agents/scripts/estado_casos.py              # casos activos (en preparación)
  python .agents/scripts/estado_casos.py --todos      # también presentados, resueltos, archivados y sin análisis
  python .agents/scripts/estado_casos.py --alertas    # solo vencidos, urgentes o sin vencimiento; sale con 1 si hay alguno

Los días hábiles restantes se calculan con los feriados oficiales de la skill calcular-plazos.
"""
import argparse
import importlib.util
import sys
from datetime import date, timedelta
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CASES_DIRECTORY = PROJECT_ROOT / "juzgados"
ANALYSIS_FILE_NAME = "analisis.md"
DEADLINES_SCRIPT = PROJECT_ROOT / ".agents" / "skills" / "calcular-plazos" / "scripts" / "calcular_plazo.py"
FRONT_MATTER_DELIMITER = "---"
ACTIVE_STATE = "en-preparacion"
# Estados internos del listado: analisis.md sin bloque de seguimiento, o caso sin analisis.md.
NO_DATA_STATE = "sin-datos"
NO_ANALYSIS_STATE = "sin-seguimiento"
DEADLINE_FIELDS = (("vencimiento_pago_voluntario", "pago voluntario"), ("vencimiento_descargo", "descargo"))
# Con esta cantidad de días hábiles o menos, el vencimiento se marca como urgente.
URGENT_BUSINESS_DAYS = 5
DATE_FORMAT = "%d/%m/%Y"


def read_front_matter(analysis_path):
    """Datos del bloque inicial "---" de analisis.md ({} si no tiene). Los valores vacíos quedan en None."""
    lines = analysis_path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != FRONT_MATTER_DELIMITER:
        return {}
    data = {}
    for line in lines[1:]:
        if line.strip() == FRONT_MATTER_DELIMITER:
            return data
        if ":" in line and not line.lstrip().startswith("#"):
            key, value = line.split(":", 1)
            value = value.split(" #", 1)[0].strip()
            data[key.strip()] = value or None
    return {}  # Bloque sin cierre: se ignora para no leer datos a medias.


def load_deadlines_module():
    """Módulo calcular_plazo.py de la skill calcular-plazos (no es un paquete importable: se carga por ruta)."""
    spec = importlib.util.spec_from_file_location("calcular_plazo", DEADLINES_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_business_day_counter():
    """(contador de días hábiles con los feriados oficiales, excepción de feriados no publicados)."""
    module = load_deadlines_module()
    return make_business_day_counter(module.NonWorkingDays()), module.MissingHolidaysError


def make_business_day_counter(non_working):
    """Función (desde, hasta) -> días hábiles según los días inhábiles de non_working (un NonWorkingDays)."""

    def business_days_between(start, end):
        """Días hábiles después de start y hasta end inclusive (negativo si end ya pasó)."""
        if end < start:
            return -business_days_between(end, start)
        count, day = 0, start
        while day < end:
            day += timedelta(days=1)
            if non_working.is_business_day(day):
                count += 1
        return count

    return business_days_between


def parse_iso_date(value):
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None


def collect_cases(include_all):
    """Casos con su próximo vencimiento: lista de dicts con ruta, estado, vencimiento y motivo."""
    cases = []
    for case_directory in sorted(path for path in CASES_DIRECTORY.glob("*/*/*") if path.is_dir()):
        analysis = case_directory / ANALYSIS_FILE_NAME
        data = read_front_matter(analysis) if analysis.is_file() else {}
        state = data.get("estado") or (NO_DATA_STATE if analysis.is_file() else NO_ANALYSIS_STATE)
        if state not in (ACTIVE_STATE, NO_DATA_STATE) and not include_all:
            continue
        deadlines = [
            (parse_iso_date(data.get(field)), label) for field, label in DEADLINE_FIELDS if parse_iso_date(data.get(field))
        ]
        cases.append({
            "relative": case_directory.relative_to(CASES_DIRECTORY).as_posix(),
            "state": state,
            "deadlines": sorted(deadlines),
            "notification": data.get("fecha_notificacion"),
            "notes": data.get("observaciones"),
        })
    return cases


def describe(case, today, business_days_between):
    """(fecha de orden, línea de texto, es alerta) de un caso."""
    if case["state"] == NO_DATA_STATE:
        return date.max, f"  ?          {case['relative']}: sin datos de seguimiento en {ANALYSIS_FILE_NAME}", True
    if case["state"] != ACTIVE_STATE:
        return date.max, f"  —          {case['relative']}: {case['state']}", False
    if not case["deadlines"]:
        reason = "falta la fecha de notificación" if not case["notification"] else "falta registrar el vencimiento"
        notes = f" ({case['notes']})" if case["notes"] else ""
        return date.min, f"  SIN FECHA  {case['relative']}: no se puede controlar el plazo, {reason}{notes}", True
    upcoming = [(deadline, label) for deadline, label in case["deadlines"] if deadline >= today]
    if not upcoming:
        deadline, label = case["deadlines"][-1]
        return deadline, f"  VENCIDO    {case['relative']}: {label} venció el {deadline.strftime(DATE_FORMAT)}", True
    deadline, label = upcoming[0]
    remaining = business_days_between(today, deadline) if business_days_between else None
    urgent = remaining is not None and remaining <= URGENT_BUSINESS_DAYS
    remaining_text = f"{remaining} días hábiles" if remaining is not None else f"{(deadline - today).days} días corridos"
    marker = "URGENTE  " if urgent else "         "
    return deadline, f"  {marker}  {case['relative']}: {label} vence el {deadline.strftime(DATE_FORMAT)} (quedan {remaining_text})", urgent


def main(arguments=None):
    parser = argparse.ArgumentParser(description="Lista los casos activos ordenados por vencimiento.")
    parser.add_argument("--todos", action="store_true", help="Incluye presentados, resueltos, archivados y casos sin análisis.")
    parser.add_argument("--alertas", action="store_true", help="Solo vencidos, urgentes o sin vencimiento; sale con 1 si hay alguno.")
    parser.add_argument("--hoy", type=date.fromisoformat, default=date.today(), help=argparse.SUPPRESS)
    options = parser.parse_args(arguments)

    business_days_between, missing_holidays_error, warning = None, (), None
    try:
        business_days_between, missing_holidays_error = load_business_day_counter()
    except (OSError, ImportError) as load_error:
        warning = f"No se pudo cargar el cálculo de días hábiles ({load_error}); se muestran días corridos."
    rows = []
    for case in collect_cases(options.todos):
        try:
            rows.append(describe(case, options.hoy, business_days_between))
        except missing_holidays_error as holidays_error:  # Feriados de un año no publicado: se informa sin cortar el listado.
            rows.append((date.min, f"  ?          {case['relative']}: no se pudieron contar los días hábiles ({holidays_error})", True))
    rows.sort(key=lambda row: row[0])
    shown = [row for row in rows if row[2]] if options.alertas else rows
    if shown:
        title = "Alertas de plazos" if options.alertas else "Casos"
        print(f"{title} al {options.hoy.strftime(DATE_FORMAT)} (urgente: {URGENT_BUSINESS_DAYS} días hábiles o menos):")
        for _, line, _ in shown:
            print(line)
    elif not options.alertas:
        print("No hay casos activos.")
    if warning:
        print(f"Aviso: {warning}", file=sys.stderr)
    return 1 if options.alertas and shown else 0


if __name__ == "__main__":
    sys.exit(main())
