"""Ciclo de dos entregas del ZIP. Solo se ejecuta con un perfil de prueba vacío."""
import json
from pathlib import Path
import secrets
import subprocess
import sys

from docx import Document

from recorrido import exercise_chat_commands
from motor.backups import backup, inventory, restore
from motor.review import current_approval
from motor.storage import Workspace, digest


def remember(program, space, archive):
    """Aprobar el caso sintético, editar su Word y comprobar un respaldo cifrado independiente."""
    result = exercise_chat_commands(program, Path(sys.executable), space.root)
    [brief] = space.cases.glob("*/*/*/descargo.md")
    subprocess.run(
        [sys.executable, "-B", ".agents/scripts/asistente.py", "aprobar", str(brief)],
        cwd=program, check=True, capture_output=True, timeout=60,
    )
    if not current_approval(brief.parent):
        raise RuntimeError("No se registró la aprobación de ensayo.")
    word = brief.with_suffix(".docx")
    document = Document(word)
    document.add_paragraph("Cambio externo de ensayo que debe conservarse.")
    document.save(word)
    password = secrets.token_urlsafe(32)
    backup(space, archive, password)
    copy = Workspace(archive.with_name("restaurado"))
    restore(archive, copy.root, password, program=program)
    if inventory(copy) != inventory(space):
        raise RuntimeError("La restauración difiere del expediente inicial.")
    print(json.dumps({**result, "aprobacion_sintetica": True, "word_editado": True, "restauracion": True}))


def evidence(space, archive):
    return {
        "expedientes": inventory(space),
        "respaldo": digest(archive),
        "configuracion": digest(space.root.parent / "configuracion.json"),
    }


def check_reopening(program, space, archive, record):
    result = subprocess.check_output(
        [sys.executable, "-B", ".agents/scripts/asistente.py", "casos"], cwd=program, timeout=60,
    )
    [brief] = space.cases.glob("*/*/*/descargo.md")
    if json.loads(result)["total"] != 1 or not current_approval(brief.parent):
        raise RuntimeError("Se perdió el caso o la aprobación al reabrir.")
    if json.loads(record.read_bytes()) != evidence(space, archive):
        raise RuntimeError("Cambió el expediente, la configuración o el respaldo.")
    print(json.dumps({"reapertura": True, "expedientes": 1, "huellas_intactas": True, "aprobacion": True}))


if __name__ == "__main__":
    program = Path.cwd().resolve()
    profile = Path.home()
    space = Workspace(profile / ".multitas/datos")
    if not (program / ".agents/proyecto.json").is_file() or not (profile / "perfil-sintetico").is_file():
        raise RuntimeError("El ensayo necesita una copia ZIP y un perfil descartable.")
    record = profile / "prueba.json"
    archive = profile / "respaldo.cifrado"
    if sys.argv[1:] == ["--reabrir"]:
        check_reopening(program, space, archive, record)
    elif not sys.argv[1:] and not record.exists() and not inventory(space):
        remember(program, space, archive)
        record.write_text(json.dumps(evidence(space, archive)), encoding="utf-8")
    else:
        raise RuntimeError("Se requiere una carpeta vacía para el inicio o --reabrir para continuar.")
