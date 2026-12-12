"""Ensayo de los contratos que usan los agentes, sin invocar un modelo ni consultar expedientes reales."""

import json
import os
import subprocess
import tempfile
from pathlib import Path

from expediente import ACT, CASE, FIELDS, create_case, write_analysis
from motor.storage import digest


def exercise_chat_commands(program, interpreter, data):
    """Ejecutar sobre una instalación de prueba vacía, nunca sobre el almacén de un usuario."""
    import pymupdf

    if any((data / "juzgados").iterdir()):
        raise ValueError("El recorrido de prueba requiere un archivo vacío.")
    environment = dict(os.environ, PATH=str(program / "sin-herramientas"), PYTHONIOENCODING="utf-8")

    def command(script, *arguments, expected=0, temporary=None):
        settings = environment.copy()
        if temporary is not None:
            settings.update(TMPDIR=temporary, TMP=temporary, TEMP=temporary)
        process = subprocess.run(
            [str(interpreter), "-B", "-X", "utf8", script, *map(str, arguments)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=settings,
            cwd=program,
            timeout=45,
            check=False,
        )
        if process.returncode != expected:
            raise RuntimeError(
                f"No se completó {script} ({process.returncode}). "
                f"{process.stderr[-400:]} {process.stdout[-240:]}"
            )
        return process.stdout

    def assistant(*arguments):
        return json.loads(command(".agents/scripts/asistente.py", *arguments))

    original = program / "aviso.pdf"
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text(
            (50, 70),
            f"ACTA DE INFRACCION {ACT}\nTitular: Ana Ejemplo\nDominio: ZZ000ZZ\n"
            "Juzgado Demo\nFecha del hecho: 01/10/2026\nEmisor ficticio\nEjercicio sin validez",
        )
        document.save(original)
    checksum = digest(original)
    reader = ".agents/skills/analizar-acta/scripts/extraer_acta.py"
    with tempfile.TemporaryDirectory() as temporary:
        command(reader, "extraer", original, temporary=temporary)
        [extracted] = Path(temporary).glob("acta_*")
        if ACT not in (extracted / "texto.txt").read_text(encoding="utf-8"):
            raise ValueError("El PDF sintético no conservó el número literal.")
        command(reader, "finalizar", extracted, temporary=temporary)
        if any(Path(temporary).iterdir()) or digest(original) != checksum:
            raise ValueError("No se retiró la lectura o cambió el original.")
    # El texto de prueba representa la salida editorial de la primera lectura, no un dictamen.
    path, review = create_case(data)
    (path.parent / "aviso.txt").unlink()
    archived = path.parent / original.name
    result = assistant("incorporar", original.name, checksum, CASE)
    if not result["archivado"] or original.exists() or digest(archived) != checksum:
        raise ValueError("El ingreso desde la raíz no conservó un único original íntegro.")
    if (data / "entrada").exists() or (data / ".privado/lotes").exists():
        raise ValueError("La carga individual activó la bandeja o creó un lote.")
    review["documentos"] = {archived.name: checksum}
    analysis = path.parent / "analisis.md"
    fields = {**FIELDS, "documento_competencia": archived.name}
    write_analysis(path.parent, review, dict(fields, conflicto_competencia="Autoridades diferentes"))
    if assistant("alcance", analysis)["available"]:
        raise ValueError("La contradicción no detuvo la redacción local.")
    write_analysis(path.parent, review, fields)
    if not assistant("alcance", analysis)["available"]:
        raise ValueError("El módulo no reconoció la autoridad confirmada.")
    verifier = ".agents/scripts/verificar_escritos.py"
    command(verifier, "--entrega", path)
    assistant("aprobar", path)
    first = assistant("exportar", CASE, "pdf")
    original_pdf = path.parent / first["archivo"]
    original_hash = digest(original_pdf)
    path.write_text(
        path.read_text(encoding="utf-8").replace("Texto sintético.", "Corrección ficticia.", 1),
        encoding="utf-8",
    )
    command(verifier, "--entrega", path, expected=1)
    review["huella"] = digest(path)
    write_analysis(path.parent, review, fields)
    command(verifier, "--entrega", path)
    final = assistant("exportar", CASE, "pdf")
    word = assistant("exportar", CASE, "docx")
    if (
        final["archivo"] == first["archivo"]
        or digest(original_pdf) != original_hash
        or digest(archived) != checksum
    ):
        raise ValueError("Se alteró el original o se sobrescribió un documento anterior.")
    if final["pendientes"] or word["pendientes"] or word["enlaces"] != final["enlaces"]:
        raise ValueError("El documento final no superó todos los controles.")
    command(".agents/scripts/verificar_rutas.py", "--datos")
    return {"ingreso": True, "conflicto": True, "correccion": True, "pdf": True, "word": True}
