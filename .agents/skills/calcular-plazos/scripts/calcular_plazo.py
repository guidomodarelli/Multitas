"""Calcula el vencimiento de un plazo en días hábiles o corridos, con los feriados oficiales.

Uso (desde la raíz del proyecto, con cualquier Python 3.10 o superior):
  python .agents/skills/calcular-plazos/scripts/calcular_plazo.py --desde 25/08/2026 --dias 30 --tipo habiles
  python .agents/skills/calcular-plazos/scripts/calcular_plazo.py --desde 25/08/2026 --dias 30 --tipo corridos
  python .agents/skills/calcular-plazos/scripts/calcular_plazo.py --desde 25/08/2026 --dias 15 --tipo habiles --excluir 08/11/2026
  python .agents/skills/calcular-plazos/scripts/calcular_plazo.py --actualizar 2027

Reglas del cómputo (ver la skill calcular-plazos):
  - El plazo se cuenta a partir del día siguiente a --desde; --desde no se cuenta.
  - Hábiles: se saltan sábados, domingos, los días inhábiles oficiales del año y los de --excluir.
  - Corridos: se cuentan todos los días; si el vencimiento cae en un día inhábil, pasa al siguiente hábil.

Feriados (se actualizan solos):
  - Fuente: el JSON oficial que usa https://www.argentina.gob.ar/feriados
    (https://www.argentina.gob.ar/sites/default/files/holidays-<año>-es.json).
  - La referencia inicial está en references/ y la actualización en .privado/calendarios/. Si falta el año, o el año en curso o uno futuro se
    consultó hace más de REFRESH_AFTER_DAYS días, se descargan de nuevo.
  - Si la descarga falla y hay datos guardados, se usan con un aviso. Si no hay datos (por ejemplo, el
    Gobierno todavía no publicó el año), no calcula: nunca supone los feriados.
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, time, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from motor.storage import workspace, inside, write_json

HOLIDAYS_DIRECTORY = Path(__file__).resolve().parents[1] / "references"
HOLIDAYS_FILE_TEMPLATE = "feriados-{year}.json"
OFFICIAL_DATA_URL_TEMPLATE = "https://www.argentina.gob.ar/sites/default/files/holidays-{year}-es.json"
OFFICIAL_PAGE_URL = "https://www.argentina.gob.ar/feriados"
DOWNLOAD_TIMEOUT_SECONDS = 30
USER_AGENT = "Mozilla/5.0 (calcular-plazos)"
REFRESH_AFTER_DAYS = 30
# Tipos del JSON oficial que son inhábiles para plazos administrativos en la Provincia de Buenos Aires.
NON_WORKING_KINDS = {"inamovible": "feriado inamovible", "trasladable": "feriado trasladable", "turistico": "turístico"}
OPTIONAL_KIND = "no_laborable"
SPECIAL_KIND = "especial"
# Un feriado especial es inhábil en la Provincia solo si la menciona; "Buenos Aires" solo también aparece en CABA.
PROVINCE_NAME = "Provincia de Buenos Aires"
CRITERIA = (
    "Inhábiles para plazos administrativos en la Provincia de Buenos Aires: feriados nacionales (Ley 27.399), "
    "días no laborables con fines turísticos y feriados especiales que mencionan a la Provincia de Buenos Aires. "
    "Los días no laborables optativos (religiosos) no se cuentan como inhábiles. Los asuetos provinciales o "
    "municipales se agregan con --excluir."
)
HTML_TAG_PATTERN = re.compile(r"<[^>]+>")
DATE_FORMAT = "%d/%m/%Y"
SATURDAY = 5
BUSINESS_DAYS = "habiles"
CALENDAR_DAYS = "corridos"
KIND_LABELS = {BUSINESS_DAYS: "hábiles", CALENDAR_DAYS: "corridos"}
WEEKDAY_NAMES = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
WEEKEND_REASON = "fin de semana"


class MissingHolidaysError(Exception):
    """No hay feriados oficiales disponibles (ni guardados ni descargables) para un año."""


def parse_date(text):
    try:
        return datetime.strptime(text.strip(), DATE_FORMAT).date()
    except ValueError as parse_error:
        raise argparse.ArgumentTypeError(f"fecha inválida '{text}': usar DD/MM/AAAA") from parse_error


def parse_local_datetime(text):
    try:
        return datetime.strptime(text.strip(), f"{DATE_FORMAT} %H:%M")
    except ValueError as error:
        raise argparse.ArgumentTypeError("usar DD/MM/AAAA HH:MM en hora local") from error


def format_date(day):
    return f"{WEEKDAY_NAMES[day.weekday()]} {day.strftime(DATE_FORMAT)}"


def convert_official_holidays(official_data, year, consulted_on):
    """Convierte el JSON oficial (schema.org ItemList) al formato de references/feriados-<año>.json."""
    non_working, optional, other_jurisdictions = [], [], []
    for element in official_data["mainEntity"]["itemListElement"]:
        item = element["item"]
        day = item["startDate"]
        if not day.startswith(str(year)):
            continue  # El JSON de un año puede traer el 1 de enero del siguiente.
        kind = (item.get("additionalProperty") or {}).get("value", "")
        name = " ".join(HTML_TAG_PATTERN.sub("", item.get("name", "")).split())
        if kind in NON_WORKING_KINDS:
            non_working.append({"fecha": day, "motivo": name, "tipo": NON_WORKING_KINDS[kind]})
        elif kind == SPECIAL_KIND and PROVINCE_NAME.lower() in name.lower():
            non_working.append({"fecha": day, "motivo": name, "tipo": "feriado especial"})
        elif kind == SPECIAL_KIND:
            other_jurisdictions.append({"fecha": day, "motivo": name})
        elif kind == OPTIONAL_KIND:
            optional.append({"fecha": day, "motivo": name})
        else:
            # Tipo desconocido: se trata como inhábil para no vencer un plazo antes de tiempo, y queda registrado.
            non_working.append({"fecha": day, "motivo": name, "tipo": f"desconocido ({kind or 'sin tipo'}): revisar"})
    return {
        "anio": year,
        "fuente": OFFICIAL_DATA_URL_TEMPLATE.format(year=year),
        "pagina": OFFICIAL_PAGE_URL,
        "consultado": consulted_on.isoformat(),
        "criterio": CRITERIA,
        "inhabiles": sorted(non_working, key=lambda entry: entry["fecha"]),
        "no_laborables_optativos": sorted(optional, key=lambda entry: entry["fecha"]),
        "especiales_otras_jurisdicciones": sorted(other_jurisdictions, key=lambda entry: entry["fecha"]),
    }


def download_official_holidays(year):
    url = OFFICIAL_DATA_URL_TEMPLATE.format(year=year)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=DOWNLOAD_TIMEOUT_SECONDS) as response:
        return json.loads(response.read().decode("utf-8"))


def needs_refresh(cached, year, today):
    consulted = date.fromisoformat(cached.get("consultado", "1970-01-01"))
    return year >= today.year and (today - consulted).days > REFRESH_AFTER_DAYS


def load_holidays(year, holidays_directory=HOLIDAYS_DIRECTORY, today=None, download=download_official_holidays, force_refresh=False, warnings=None):
    """{fecha: motivo} de los días inhábiles oficiales de un año, descargándolos si hace falta."""
    today = today or date.today()
    warnings = warnings if warnings is not None else []
    filename = HOLIDAYS_FILE_TEMPLATE.format(year=year)
    provided = holidays_directory / filename
    holidays_file = inside(workspace().private, f"calendarios/{filename}") if holidays_directory == HOLIDAYS_DIRECTORY else provided
    source = holidays_file if holidays_file.is_file() else provided
    try:
        cached = json.loads(source.read_text(encoding="utf-8")) if source.is_file() else None
        if cached is not None and (cached.get("anio") != year or not cached.get("inhabiles")):
            raise ValueError("El calendario no corresponde al año buscado.")
    except (OSError, ValueError, AttributeError) as error:
        raise MissingHolidaysError(f"Calendario de {year} dañado. Verificar la fuente oficial.") from error
    if cached is None or force_refresh or needs_refresh(cached, year, today):
        try:
            cached = convert_official_holidays(download(year), year, today)
            if not cached["inhabiles"]:
                cached = None
                raise ValueError("El portal no publicó fechas válidas.")
            write_json(holidays_file, cached)
        except (urllib.error.URLError, OSError, ValueError, KeyError) as download_error:
            if cached is None:
                raise MissingHolidaysError(
                    f"no hay feriados oficiales de {year}: no están guardados y no se pudieron descargar de "
                    f"{OFFICIAL_DATA_URL_TEMPLATE.format(year=year)} ({download_error}). Si el Gobierno todavía no "
                    "los publicó, no se puede calcular un plazo que entre en ese año."
                ) from download_error
            warnings.append(
                f"No se pudieron actualizar los feriados de {year} ({download_error}); se usan los consultados el {cached['consultado']}."
            )
    return {date.fromisoformat(entry["fecha"]): entry["motivo"] for entry in cached["inhabiles"]}


LOCAL_CALENDAR = HOLIDAYS_DIRECTORY / "asuetos-pba.json"
PAYMENT_DAYS = 30
DEFENSE_DAYS = 15


LOCAL_SCOPES = {"provincial", "municipal"}


def _local_records(office):
    """Registros de la sede, validados: ámbito admitido y fuente https."""
    if not office or office == "general":
        return {}
    try:
        records = json.loads(LOCAL_CALENDAR.read_text(encoding="utf-8"))[office]
        for item in records.values():
            if item["ambito"] not in LOCAL_SCOPES or not item["fuente"].startswith("https://"):
                raise ValueError("ámbito o fuente inválidos")
        return records
    except (OSError, KeyError, ValueError, TypeError, AttributeError) as error:
        raise ValueError(f"No se pudo verificar el calendario local de {office}. Revisá la sede y sus fuentes.") from error


def local_holidays(office):
    """Aplicar únicamente las exclusiones documentadas y confirmadas para la sede administrativa elegida.

    Cada registro indica su ámbito (asueto provincial o municipal), el organismo alcanzado y la fuente.
    Un registro con `verificacion` es un aviso sin confirmar (por ejemplo, sin año ni acto administrativo):
    no corre el plazo y se informa aparte con `unconfirmed_closures`. Los feriados generales provienen del
    calendario nacional y no se repiten aquí.
    """
    found = {}
    for day, item in _local_records(office).items():
        if item.get("verificacion"):
            continue
        sources = " y ".join(filter(None, (item["fuente"], item.get("anexo"))))
        found[date.fromisoformat(day)] = f"{item['motivo']}, asueto {item['ambito']} ({sources})"
    return found


def unconfirmed_closures(office):
    """Avisos de cierre de la sede pendientes de confirmación: fecha -> motivo y verificación pendiente."""
    return {
        date.fromisoformat(day): f"{item['motivo']} ({item['fuente']}). {item['verificacion']}"
        for day, item in _local_records(office).items()
        if item.get("verificacion")
    }


class NonWorkingDays:
    """Días inhábiles: fines de semana, feriados oficiales por año (carga perezosa) y exclusiones manuales."""

    def __init__(self, extra_excluded=(), holiday_loader=load_holidays, *, office=None):
        self.extra_excluded = {day: "excluido manualmente (asueto o día inhábil local)" for day in extra_excluded}
        self.extra_excluded.update(local_holidays(office))
        self.holiday_loader = holiday_loader
        self.holidays_by_year = {}

    def reason(self, day):
        """Motivo por el que el día es inhábil, o None si es hábil."""
        if day.weekday() >= SATURDAY:
            return WEEKEND_REASON
        if day.year not in self.holidays_by_year:
            self.holidays_by_year[day.year] = self.holiday_loader(day.year)
        return self.holidays_by_year[day.year].get(day) or self.extra_excluded.get(day)

    def is_business_day(self, day):
        return self.reason(day) is None


def compute_deadline(start, days, kind, non_working_days):
    """Devuelve (vencimiento, días inhábiles salteados que no son fin de semana, si se corrió al siguiente hábil)."""
    if days < 1:
        raise ValueError("la cantidad de días debe ser al menos 1")
    skipped = []
    if kind == BUSINESS_DAYS:
        current, counted = start, 0
        while counted < days:
            current += timedelta(days=1)
            reason = non_working_days.reason(current)
            if reason is None:
                counted += 1
            elif reason != WEEKEND_REASON:
                skipped.append((current, reason))
        return current, skipped, False
    current, moved = start + timedelta(days=days), False
    while not non_working_days.is_business_day(current):
        reason = non_working_days.reason(current)
        if reason != WEEKEND_REASON:
            skipped.append((current, reason))
        current += timedelta(days=1)
        moved = True
    return current, skipped, moved


def dve_perfection(available, calendar, outage=None):
    """Fecha de perfeccionamiento conforme al Anexo II de la Resolución 125/2023."""
    ordinary = compute_deadline(available, 1, BUSINESS_DAYS, calendar)[0]
    if outage is None:
        return ordinary

    started, restored = outage
    if restored <= started:
        raise ValueError("La rehabilitación del DVE debe ser posterior al inicio de la caída.")
    if (
        restored - started < timedelta(hours=24)
        or started > datetime.combine(ordinary, time.min)
        or restored <= datetime.combine(available, time.min)
    ):
        return ordinary

    # El primer lunes debe ser posterior al día de rehabilitación.
    monday = restored.date() + timedelta(days=7 - restored.weekday())
    while not calendar.is_business_day(monday):
        monday += timedelta(days=1)
    return monday


def print_dve(options, calendar, warnings):
    perfection = dve_perfection(options.dve_disponibilidad, calendar, options.dve_caida)
    pending = []
    if options.dve_alta is None:
        pending.append("falta acreditar el alta del destinatario en el DVE")
    elif options.dve_alta > options.dve_disponibilidad:
        pending.append("el alta documentada es posterior a la disponibilidad")
    if not options.dve_constancia:
        pending.append("falta acreditar el destinatario y el instrumento íntegro vinculado a la actuación")
    if options.dve_fecha_sistema != perfection:
        pending.append(
            f"el sistema informa {format_date(options.dve_fecha_sistema)} y el cálculo difiere"
            if options.dve_fecha_sistema else "falta la fecha de perfeccionamiento que informa el sistema"
        )
    if options.dve_caida_pendiente:
        pending.append("quedó pendiente determinar el efecto de una caída del DVE")
    if options.dve_caida:
        started, restored = options.dve_caida
        if started.date() < options.dve_disponibilidad == restored.date():
            pending.append("cotejar las horas de rehabilitación y de puesta a disposición en la misma fecha")
    control_end = max(perfection, options.dve_fecha_sistema or perfection)
    for day, reason in sorted(unconfirmed_closures(options.sede).items()):
        if options.dve_disponibilidad < day <= control_end and day not in calendar.extra_excluded:
            pending.append(f"cierre local pendiente el {format_date(day)}: {reason}")
    if warnings:
        pending.append("se usó un calendario guardado que no se pudo actualizar")

    print(f"Disponibilidad en DVE: {format_date(options.dve_disponibilidad)}.")
    label = "Fecha de control del DVE" if pending else "Perfeccionamiento del DVE corroborado"
    print(f"{label}: {format_date(perfection)}, 00:00.")
    for reason in pending:
        print(f"Pendiente: {reason}.")


def compare_pba(received, coupon, calendar):
    """Comparar hipótesis del art. 35 sin elegir el régimen ni confirmar vencimientos."""
    if coupon and coupon < received:
        raise ValueError("El cupón es anterior a la recepción. Revisá las constancias antes de calcular.")
    scenarios = []
    for kind in (BUSINESS_DAYS, CALENDAR_DAYS):
        payment = compute_deadline(received, PAYMENT_DAYS, kind, calendar)[0]
        defense = compute_deadline(payment, DEFENSE_DAYS, kind, calendar)[0]
        scenarios.append((kind, payment, defense, "recepción"))
        if coupon:
            alternative = compute_deadline(coupon, DEFENSE_DAYS, kind, calendar)[0]
            scenarios.append((kind, coupon, alternative, "cupón"))
    return scenarios


CITY_VOLUNTARY_DAYS = 40
CITY_LIMITS = (
    "El plazo de 5 días para consentir o pedir el pase a la Justicia (Ley 1217, arts. 24 y 25) no se calcula: "
    "falta acreditar el calendario de días inhábiles de la Ciudad.",
    "No está acreditado si un plazo de días corridos que termina en día inhábil pasa al día hábil siguiente.",
)


def city_control(notified):
    """Fecha de control de la Ciudad: 40 días corridos desde la notificación (Ley 1217, art. 13; Ley 451, art. 18).

    No usa el calendario bonaerense ni los asuetos de sus sedes. Devuelve la fecha y las limitaciones.
    """
    return notified + timedelta(days=CITY_VOLUNTARY_DAYS), CITY_LIMITS


def print_comparison(received, coupon, calendar):
    scenarios = compare_pba(received, coupon, calendar)
    print("Hipótesis de control. Vencimientos sin confirmar.")
    for kind, payment, defense, origin in scenarios:
        print(f"{origin}, {KIND_LABELS[kind]}: pago {format_date(payment)}, descargo {format_date(defense)}.")
    for label, position in (("pago", 1), ("descargo", 2)):
        earliest = min(row[position] for row in scenarios)
        print(f"Control preventivo de {label}: {format_date(earliest)}.")
    last = max(row[2] for row in scenarios)
    for day, reason in sorted(calendar.extra_excluded.items()):
        if received < day <= last:
            print(f"Exclusión local: {format_date(day)} — {reason}.")


def main(arguments=None):
    parser = argparse.ArgumentParser(description="Calcula el vencimiento de un plazo con los feriados oficiales.")
    parser.add_argument("--desde", type=parse_date, help="Fecha desde la que corre el plazo (no se cuenta), DD/MM/AAAA.")
    parser.add_argument("--dias", type=int, help="Cantidad de días del plazo.")
    parser.add_argument("--tipo", choices=(BUSINESS_DAYS, CALENDAR_DAYS), help="Días hábiles o corridos.")
    parser.add_argument("--sede", help="Identificador del juzgado con asueto registrado o general.")
    parser.add_argument("--territorio", choices=("ar-b", "ar-c"), default="ar-b", help="Módulo territorial del expediente.")
    parser.add_argument("--comparar-pba", action="store_true", help="Comparar escenarios de pago y descargo.")
    parser.add_argument("--cupon", type=parse_date, help="Fecha impresa del cupón, solo para comparar.")
    parser.add_argument("--excluir", default="", help="Asuetos o días inhábiles locales, separados por coma (DD/MM/AAAA).")
    parser.add_argument("--actualizar", type=int, metavar="AÑO", help="Solo descarga y guarda los feriados oficiales de ese año.")
    dve = parser.add_argument_group("Domicilio Vial Electrónico bonaerense")
    dve.add_argument("--dve-disponibilidad", type=parse_date, help="Puesta a disposición del acto, DD/MM/AAAA.")
    dve.add_argument("--dve-alta", type=parse_date, help="Fecha de alta acreditada del destinatario, DD/MM/AAAA.")
    dve.add_argument("--dve-fecha-sistema", type=parse_date, help="Perfeccionamiento informado por el DVE, DD/MM/AAAA.")
    dve.add_argument("--dve-constancia", action="store_true", help="Destinatario y acto íntegro vinculados y acreditados.")
    outage = dve.add_mutually_exclusive_group()
    outage.add_argument("--dve-caida", type=parse_local_datetime, nargs=2, metavar=("INICIO", "REHABILITACIÓN"))
    outage.add_argument("--dve-caida-pendiente", action="store_true", help="Indisponibilidad con efecto por aclarar.")
    options = parser.parse_args(arguments)
    if options.dve_disponibilidad:
        if (
            options.territorio != "ar-b" or not options.sede or options.desde or options.comparar_pba
            or options.dias is not None or options.tipo or options.actualizar is not None
        ):
            parser.error("--dve-disponibilidad requiere --sede bonaerense y un cálculo independiente.")
    elif any((
        options.dve_alta, options.dve_fecha_sistema, options.dve_constancia,
        options.dve_caida, options.dve_caida_pendiente,
    )):
        parser.error("Las opciones de evidencia DVE requieren --dve-disponibilidad.")
    if options.cupon and not options.comparar_pba:
        parser.error("--cupon requiere --comparar-pba")
    if options.comparar_pba and (not options.desde or not options.sede or options.actualizar is not None
                                 or options.dias is not None or options.tipo):
        parser.error("--comparar-pba requiere --desde y --sede, sin --actualizar, --dias ni --tipo")
    if options.territorio == "ar-c":
        if not options.desde or options.sede or options.excluir or options.comparar_pba or options.dias or options.tipo:
            parser.error("--territorio ar-c solo admite --desde con la fecha de notificación")
        control, limits = city_control(options.desde)
        print("Ciudad Autónoma de Buenos Aires. Fecha de control, sin confirmar como vencimiento.")
        print(f"Pago voluntario con 50 % o pedido de audiencia ante la UACF: 40 días corridos, hasta el {format_date(control)}.")
        for limit in limits:
            print(f"Limitación: {limit}")
        return 0
    warnings = []
    try:
        if options.actualizar:
            holidays = load_holidays(options.actualizar, force_refresh=True, warnings=warnings)
            print(f"Feriados oficiales de {options.actualizar} actualizados: {len(holidays)} días inhábiles.")
        else:
            if not (options.comparar_pba or options.dve_disponibilidad) and (
                options.desde is None or options.dias is None or options.tipo is None
            ):
                parser.error("--desde, --dias y --tipo son obligatorios para calcular un plazo")
            extra = [parse_date(text) for text in options.excluir.split(",") if text.strip()]
            loader = lambda year: load_holidays(year, warnings=warnings)  # noqa: E731 (carga con los avisos de esta ejecución)
            calendar = NonWorkingDays(extra, loader, office=options.sede)
            if options.dve_disponibilidad:
                print_dve(options, calendar, warnings)
                return 0
            if options.comparar_pba:
                print_comparison(options.desde, options.cupon, calendar)
                return 0
            deadline, skipped, moved = compute_deadline(options.desde, options.dias, options.tipo, calendar)
            print(f"Plazo: {options.dias} días {KIND_LABELS[options.tipo]}, contados desde el día siguiente al {format_date(options.desde)}.")
            print(f"Vencimiento: {format_date(deadline)}.")
            if moved:
                print("El vencimiento caía en un día inhábil y se corrió al siguiente día hábil.")
            for day, reason in skipped:
                print(f"  Día inhábil no computado: {format_date(day)} — {reason}.")
            for day, reason in sorted(unconfirmed_closures(options.sede).items()):
                if options.desde < day <= deadline:
                    print(f"Salvedad: aviso de cierre sin confirmar el {format_date(day)}, computado como hábil — {reason}")
            print("Verificar asuetos provinciales o municipales y agregarlos con --excluir si corresponde.")
    except (MissingHolidaysError, ValueError) as computation_error:
        print(f"calcular_plazo.py: no se pudo calcular: {computation_error}", file=sys.stderr)
        return 1
    finally:
        for warning in warnings:
            print(f"Aviso: {warning}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
