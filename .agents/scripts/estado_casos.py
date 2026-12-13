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

from motor.constants import ACTIVE as ACTIVE_STATE, ANALYSIS as ANALYSIS_FILE_NAME, PROGRAM as PROJECT_ROOT
from motor.constants import BRIEF, CABA, CLOSED, CONTRACT_KEYS, STAGES, STATES
from motor.territories import catalog, select
from motor.storage import inside, read_front_matter, workspace

CASES_DIRECTORY = None  # Compatibilidad con consumidores que proveen otra ubicación.
DEADLINES_SCRIPT = PROJECT_ROOT / ".agents" / "skills" / "calcular-plazos" / "scripts" / "calcular_plazo.py"
# Estados internos del listado: analisis.md sin bloque de seguimiento, o caso sin analisis.md.
NO_DATA_STATE = "sin-datos"
NO_ANALYSIS_STATE = "sin-seguimiento"
DEADLINE_FIELDS = (("vencimiento_pago_voluntario", "pago voluntario"), ("vencimiento_descargo", "descargo"))
# Jurisdicciones cuyos plazos registrados se cuentan en días corridos (Ley 1217, art. 13, en la Ciudad).
CALENDAR_DAYS_TERRITORIES = frozenset({CABA})
UNVERIFIED_LOCAL_COMPUTATION = "plazo posterior a la resolución sin cómputo local acreditado: controlarlo con la notificación"
# Con esta cantidad de días hábiles o menos, el vencimiento se marca como urgente.
URGENT_BUSINESS_DAYS = 5
DATE_FORMAT = "%d/%m/%Y"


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
    if not isinstance(value, str) or len(value) != 10 or value[4] != "-" or value[7] != "-":
        return None
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None


def collect_cases(include_all, cases_directory=None, *, selected=None):
    """Conservar expedientes históricos y señalar datos rotos sin ocultar los demás casos."""
    cases = []
    cases_directory = (cases_directory or CASES_DIRECTORY or workspace().cases).resolve()
    folders = [inside(cases_directory, selected)] if selected else sorted(cases_directory.glob("*/*/*"))
    for folder in folders:
        if not folder.is_dir():
            continue
        relative = folder.relative_to(cases_directory).as_posix()
        try:
            folder = inside(cases_directory, relative)
            analysis = inside(folder, ANALYSIS_FILE_NAME)
        except ValueError as error:
            print(f"Aviso: se omitió una referencia externa. {error}", file=sys.stderr)
            continue
        issues = []
        try:
            data = read_front_matter(analysis) if analysis.is_file() else {}
        except (OSError, UnicodeError):
            data = {}
            issues.append("no se pudo leer el análisis")
        state = data.get("estado") or (NO_DATA_STATE if analysis.is_file() else NO_ANALYSIS_STATE)
        if not include_all and state in {*CLOSED, NO_ANALYSIS_STATE, "presentado"} and not data.get("vencimiento_recurso"):
            continue
        stage = data.get("etapa")
        if stage and stage not in STAGES:
            issues.append("etapa desconocida")
        if state not in {*STATES, NO_DATA_STATE, NO_ANALYSIS_STATE}:
            issues.append("estado desconocido")
        for key, value in data.items():
            if value and key.startswith(("fecha_", "vencimiento_")) and not parse_iso_date(value):
                issues.append(f"fecha inválida en {key}")
        deadline_fields = DEADLINE_FIELDS if state == ACTIVE_STATE else ()
        if state in {"pendiente-resolucion", "presentado", "en-recurso"}:
            deadline_fields = (("vencimiento_recurso", "recurso"),)
        notification = data.get("fecha_notificacion" if state == ACTIVE_STATE else "fecha_notificacion_resolucion")
        calendar_days = False
        if CONTRACT_KEYS & data.keys():
            decision = select(catalog(), data)
            if decision.module in CALENDAR_DAYS_TERRITORIES:
                # Solo el plazo inicial (pago voluntario o pedido de audiencia) está acreditado en días
                # corridos. El cómputo local de los plazos posteriores a la resolución no lo está.
                calendar_days = deadline_fields == DEADLINE_FIELDS
                if not calendar_days and deadline_fields:
                    issues.append(UNVERIFIED_LOCAL_COMPUTATION)
            if not decision.available:
                issues.append(decision.reason)
                deadline_fields = ()
            if not parse_iso_date(notification):
                if any(data.get(field) for field, _ in deadline_fields):
                    issues.append("vencimiento sin recepción acreditada")
                deadline_fields = ()
        deadlines = [(parse_iso_date(data[field]), label) for field, label in deadline_fields if parse_iso_date(data.get(field))]
        if stage == "listo" and data.get("alcance") != "analisis":
            from verificar_escritos import check_descargo
            if check_descargo(folder / BRIEF, delivery=True)[0]:
                stage = "revision"
                issues.append("repetir el control de entrega")
        cases.append({
            "relative": folder.relative_to(cases_directory).as_posix(),
            "state": state, "stage": stage, "scope": data.get("alcance"),
            "deadlines": sorted(deadlines), "notification": notification,
            "notes": data.get("observaciones"), "coupon": data.get("fecha_cupon"),
            "issues": issues, "fields": data, "calendar_days": calendar_days,
        })
    return cases


def describe(case, today, business_days_between, threshold=URGENT_BUSINESS_DAYS, missing_calendar=()):
    """Cada plazo conserva su alerta aunque el otro esté vencido o falte su calendario."""
    state = case["state"]
    messages = list(case["issues"])
    if state == NO_DATA_STATE:
        messages.append(f"sin datos de seguimiento en {ANALYSIS_FILE_NAME}")
    elif state in {ACTIVE_STATE, "en-recurso"} and not case["deadlines"]:
        reason = "falta la fecha de notificación" if not case["notification"] else "falta registrar el vencimiento"
        notes = f" ({case['notes']})" if case["notes"] else ""
        messages.append(f"SIN FECHA · no se puede controlar el plazo, {reason}{notes}")
    elif state == "pendiente-resolucion":
        messages.append("controlar si se recibió la resolución")
    urgent = bool(messages)
    # Una fecha de pago no resuelve una duda sobre el descargo. Conservar la
    # salvedad junto a los cálculos sin convertir toda nota en una alerta.
    if case["deadlines"] and case["notes"]:
        messages.append(f"Observaciones · {case['notes']}")
    if case["coupon"]:
        messages.append(f"cupón impreso {case['coupon']}")
    for deadline, label in case["deadlines"]:
        formatted = deadline.strftime(DATE_FORMAT)
        if deadline < today:
            messages.append(f"VENCIDO · {label} venció el {formatted}")
            urgent = True
        elif deadline == today:
            messages.append(f"HOY · {label} vence el {formatted}")
            urgent = True
        else:
            if case.get("calendar_days"):
                remaining = (deadline - today).days
                close = remaining <= threshold
                urgent |= close
                marker = "URGENTE · " if close else ""
                messages.append(f"{marker}{label} vence el {formatted} (quedan {remaining} días corridos)")
                continue
            try:
                remaining = business_days_between(today, deadline) if business_days_between else None
            except missing_calendar:
                messages.append(f"{label} registrado para el {formatted}, falta calendario oficial")
                urgent = True
                continue
            close = remaining is None or remaining <= threshold
            urgent |= close
            marker = "URGENTE · " if close else ""
            left = f"{remaining} días hábiles" if remaining is not None else f"{(deadline - today).days} días corridos"
            messages.append(f"{marker}{label} vence el {formatted} (quedan {left})")
    if not messages:
        messages.append(state)
    stage = case["stage"] or state
    action = "solo análisis" if case["scope"] == "analisis" else stage
    ordering = next((day for day, _ in case["deadlines"] if day >= today), None)
    if ordering is None:
        ordering = case["deadlines"][-1][0] if case["deadlines"] else (date.min if urgent else date.max)
    return ordering, f"  {case['relative']} · {action} · " + " | ".join(messages), urgent


def preview(cases):
    """Vista de compatibilidad, sin reescribir el bloque de ningún expediente."""
    for case in cases:
        if case["state"] == NO_ANALYSIS_STATE:
            result = "histórico sin análisis, conservar"
        elif case["issues"] or not case["scope"] or not case["stage"]:
            result = "revisar alcance, estado y datos pendientes"
        else:
            result = "seguimiento registrado"
        print(f"{case['relative']} · {result}")
def main(arguments=None):
    parser = argparse.ArgumentParser(description="Lista los casos activos ordenados por vencimiento.")
    parser.add_argument("--todos", action="store_true", help="Incluye presentados, resueltos, archivados y casos sin análisis.")
    parser.add_argument("--alertas", action="store_true", help="Solo vencidos, urgentes o sin vencimiento; sale con 1 si hay alguno.")
    parser.add_argument("--hoy", type=date.fromisoformat, default=date.today(), help=argparse.SUPPRESS)
    parser.add_argument("--umbral", type=int, choices=(1, 3, 5, 10, 15), default=URGENT_BUSINESS_DAYS)
    parser.add_argument("--vista-previa", action="store_true", help="Simula la lectura de estados históricos sin modificarlos.")
    options = parser.parse_args(arguments)
    if options.vista_previa:
        preview(collect_cases(True))
        return 0

    business_days_between, missing_holidays_error, warning = None, (), None
    try:
        business_days_between, missing_holidays_error = load_business_day_counter()
    except (OSError, ImportError) as load_error:
        warning = f"No se pudo cargar el cálculo de días hábiles ({load_error}); se muestran días corridos."
    rows = [describe(case, options.hoy, business_days_between, options.umbral, missing_holidays_error)
            for case in collect_cases(options.todos)]
    rows.sort(key=lambda row: (row[0], row[1].split("plazo, ")[-1] if row[0] == date.min else ""))
    shown = [row for row in rows if row[2]] if options.alertas else rows
    if shown:
        title = "Alertas de plazos" if options.alertas else "Casos"
        print(f"{title} al {options.hoy.strftime(DATE_FORMAT)} (urgente: {options.umbral} días hábiles o menos):")
        for _, line, _ in shown:
            print(line)
    elif not options.alertas:
        print("No hay casos activos.")
    if warning:
        print(f"Aviso: {warning}", file=sys.stderr)
    return 1 if options.alertas and shown else 0


if __name__ == "__main__":
    sys.exit(main())
