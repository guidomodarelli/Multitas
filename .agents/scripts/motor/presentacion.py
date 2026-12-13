"""Instrucciones de presentación por órgano, separadas del escrito. Nunca envían ni presentan nada."""

from .territories import catalog, select

FIELDS = ("canales", "firma", "adjuntos", "formatos", "horarios", "constancia")
# Avisos del órgano que la persona debe conocer antes de elegir la vía (por ejemplo, la pérdida de un descuento).
NOTES = ("advertencia",)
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
    pending = [key for key in FIELDS if not channel.get(key)]
    if pending:
        result["sin_acreditar"] = pending
    return result
