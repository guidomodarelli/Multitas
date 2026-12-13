"""Nombres estables compartidos por el chat, los controles y la interfaz local."""

from pathlib import Path

PROGRAM = Path(__file__).resolve().parents[4]
RESOURCES = PROGRAM / ".agents"
ENGINE_VERSION = 1
SCHEMA = 1
ANALYSIS = "analisis.md"
BRIEF = "descargo.md"
CASES = "juzgados"
INBOX = "entrada"
ORIGINAL_EXTENSIONS = frozenset({".pdf", ".jpg", ".jpeg", ".png"})
PRIVATE_DIRECTORY_MODE = 0o700
PRIVATE = ".privado"
RETENTION_JOURNAL = "jornadas.json"
BACKUP_STATUS = "respaldos.json"
PBA = "ar-b"
CABA = "ar-c"
PROCEDURE = "descargo"
DOCUMENT_ONLY = "documental"
CONTROL_FILE = "control.json"
ACTIVE = "en-preparacion"
CLOSED = {"resuelto", "archivado"}
STATES = {ACTIVE, "presentado", "pendiente-resolucion", "en-recurso", *CLOSED}
STAGES = {"recibido", "pendiente-documentacion", "analisis", "redaccion", "revision", "listo"}
# Claves exclusivas del bloque de seguimiento del contrato territorial. Un análisis nuevo incompleto
# nunca cae en el control histórico bonaerense.
CONTRACT_KEYS = frozenset({"territorio", "esquema", "alcance", "etapa", "autoridad", "procedimiento", "sede"})

# Sección del petitorio y, si corresponde, sección obligatoria del fundamento subsidiario, por jurisdicción.
# La plantilla bonaerense numera I–X con IX BIS; la de la Ciudad, I–V sin sección subsidiaria propia.
PETITION_SECTIONS = {PBA: ("X", "IX BIS"), CABA: ("V", None)}
# Domicilio que debe constar en el encabezado de cada jurisdicción: la Provincia exige el real; la Ciudad,
# el legal constituido en su ejido (Ley 1217, art. 16).
HEADER_DOMICILE = {PBA: "domicilio real", CABA: "domicilio legal"}
