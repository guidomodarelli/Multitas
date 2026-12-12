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
PROCEDURE = "descargo"
DOCUMENT_ONLY = "documental"
CONTROL_FILE = "control.json"
ACTIVE = "en-preparacion"
CLOSED = {"resuelto", "archivado"}
STATES = {ACTIVE, "presentado", "pendiente-resolucion", "en-recurso", *CLOSED}
STAGES = {"recibido", "pendiente-documentacion", "analisis", "redaccion", "revision", "listo"}
