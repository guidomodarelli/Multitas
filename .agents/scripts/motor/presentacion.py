"""Instrucciones de presentación por órgano, separadas del escrito. Nunca envían ni presentan nada."""

from .territories import catalog, select

FIELDS = ("canales", "requisitos", "firma", "adjuntos", "formatos", "horarios", "constancia")
# Avisos del órgano que la persona debe conocer antes de elegir la vía (por ejemplo, la pérdida de un descuento).
NOTES = ("advertencia", "observaciones")
# Datos oficiales que la fuente publica como contacto o para otro trámite: se muestran como opción, nunca se descartan.
UNCONFIRMED_WARNING = (
    "La fuente oficial publica estos datos como contacto o para otro trámite y no confirma que sirvan para presentar "
    "el descargo. Se pueden usar, pero conviene confirmarlos con el juzgado y pedir constancia de recepción."
)
NOTICE = "El asistente no envía ni presenta el escrito. La presentación la hace la persona por el canal indicado."


def instructions(fields, modules=None):
    """Devolver solo los requisitos acreditados del órgano elegido, con su fuente, o el motivo del límite."""
    modules = modules or catalog()
    decision = select(modules, fields)
    if not decision.available:
        return {"disponible": False, "motivo": decision.reason, "aviso": NOTICE}
    organs = modules[decision.module].get("_organos", {}).get("organos", [])
    organ = next((item for item in organs if item["id"] == decision.organo), None)
    channel = (organ or {}).get("presentacion", {})
    if not channel or not channel.get("fuente"):
        return {
            "disponible": False,
            "motivo": "No hay requisitos de presentación acreditados para este órgano. Consultarlos en la notificación.",
            "aviso": NOTICE,
        }
    result = {key: channel[key] for key in (*FIELDS, *NOTES) if channel.get(key)}
    result.update(disponible=True, organo=organ["nombre"], fuente=channel["fuente"], consulta=channel.get("consulta", ""), aviso=NOTICE)
    if channel.get("fuentes"):
        result["fuentes"] = [source["url"] for source in channel["fuentes"]]
    # Regla común del territorio (por ejemplo, Ley 13.927, art. 35, inc. g): se muestra con su norma, aparte de lo del órgano.
    base = modules[decision.module].get("_organos", {}).get("presentacion_base")
    if base:
        result["base_legal"] = {key: base[key] for key in ("texto", "norma", "url")}
    if channel.get("sin_confirmar"):
        result["sin_confirmar"] = dict(channel["sin_confirmar"], advertencia=UNCONFIRMED_WARNING)
    pending = [key for key in FIELDS if not channel.get(key)]
    if pending:
        result["sin_acreditar"] = pending
    return result
