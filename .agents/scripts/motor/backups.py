"""Respaldo cifrado y transición voluntaria. Ninguna operación elimina el árbol original."""

import hashlib
import json
import os
import secrets
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from .constants import CASES, INBOX, PRIVATE, PROGRAM
from .locking import exclusive
from .paths import MAX_RELATIVE_PATH_LENGTH
from .storage import Workspace, configuration, digest, inside, read_json, workspace, write_json

MAGIC = b"DESCARGOS-1\n"
SALT_LENGTH = 16
IV_LENGTH = 12
TAG_LENGTH = 16
CHUNK = 1024 * 1024
MANIFEST = "inventario.json"
DATA_FOLDERS = (CASES, INBOX, PRIVATE + "/lotes", PRIVATE + "/evidencia")


def inventory(space):
    records = {}
    collisions = set()
    for name in DATA_FOLDERS:
        folder = inside(space.root, name)
        if not folder.exists():
            continue
        if not folder.is_dir():
            raise ValueError("Una ubicación de datos no es una carpeta.")
        for directory, folders, filenames in os.walk(folder, onerror=raise_access_error):
            for part in sorted(folders + filenames):
                relative = (Path(directory) / part).relative_to(space.root).as_posix()
                path = inside(space.root, relative)
                if relative.casefold() in collisions or len(relative) > MAX_RELATIVE_PATH_LENGTH:
                    raise ValueError("Colisión o ruta demasiado larga. Revisá la simulación antes de copiar.")
                collisions.add(relative.casefold())
                if not path.is_dir():
                    if not path.is_file():
                        raise ValueError("Hay una entrada de datos que no es un archivo regular.")
                    records[relative] = {"bytes": path.stat().st_size, "sha256": digest(path)}
    return records


def validate_references(space, records):
    """Comprobar vínculos por huella, incluso si un mismo documento cubre varias actas."""
    count = 0
    for name in records:
        if not name.startswith(PRIVATE + "/lotes/") or not name.endswith(".json"):
            continue
        data = read_json(inside(space.root, name))
        if not isinstance(data, dict) or not isinstance(data.get("documentos"), list):
            raise ValueError("El índice de referencias del lote está incompleto.")
        for item in data["documentos"]:
            target = item.get("destino")
            if not target:
                continue
            if (
                not target.startswith(CASES + "/")
                or target not in records
                or records[target]["sha256"] != item.get("sha256")
            ):
                raise ValueError(
                    "Una referencia del lote está rota. Conservar la fuente y revisar el original."
                )
            links = item.get("asociaciones", {})
            if not links or not isinstance(links, dict):
                raise ValueError("Faltan asociaciones de páginas en una referencia archivada.")
            for relative, numbers in links.items():
                inside(space.cases, relative)
                if (
                    len(relative.split("/")) != 3
                    or not isinstance(numbers, list)
                    or not numbers
                    or not all(type(number) is int and number > 0 for number in numbers)
                ):
                    raise ValueError("La referencia de expediente o de páginas no es válida.")
                count += 1
    return count


def preview(space):
    """Contar originales y derivados sin divulgar nombres ni alterar la instalación."""
    records = inventory(space)
    return {
        "archivos": len(records),
        "bytes": sum(item["bytes"] for item in records.values()),
        "referencias": validate_references(space, records),
        "entrada": sum(name.startswith(INBOX + "/") for name in records),
        "huellas_repetidas": len(records) - len({item["sha256"] for item in records.values()}),
        "pdf": sum(name.lower().endswith(".pdf") for name in records),
    }


def raise_access_error(error):
    raise ValueError("No se pudo leer todo el espacio privado. Revisá los permisos.") from error


def separate(source, destination):
    if source.resolve().is_relative_to(destination.resolve()) or destination.resolve().is_relative_to(
        source.resolve()
    ):
        raise ValueError("Elegí un destino independiente de los datos y del programa.")


def key_for(password, salt):
    if len(password) < 12:
        raise ValueError("Usá una contraseña de respaldo de al menos 12 caracteres.")
    return Scrypt(salt=salt, length=32, n=2**15, r=8, p=1).derive(password.encode("utf-8"))


def encrypt(source, target, password):
    salt, nonce = secrets.token_bytes(SALT_LENGTH), secrets.token_bytes(IV_LENGTH)
    cipher = Cipher(algorithms.AES(key_for(password, salt)), modes.GCM(nonce)).encryptor()
    target.write(MAGIC + salt + nonce)
    source.seek(0)
    for chunk in iter(lambda: source.read(CHUNK), b""):
        target.write(cipher.update(chunk))
    target.write(cipher.finalize() + cipher.tag)
    target.flush()
    os.fsync(target.fileno())


def decrypt(source, output, password):
    """Nunca se interpreta el contenido antes de autenticar el último byte."""
    with source.open("rb") as stream:
        if stream.read(len(MAGIC)) != MAGIC:
            raise ValueError("Formato de respaldo desconocido.")
        salt, nonce = stream.read(SALT_LENGTH), stream.read(IV_LENGTH)
        size = source.stat().st_size - stream.tell() - TAG_LENGTH
        if size <= 0:
            raise ValueError("Respaldo truncado.")
        cipher = Cipher(algorithms.AES(key_for(password, salt)), modes.GCM(nonce)).decryptor()
        while size:
            chunk = stream.read(min(CHUNK, size))
            if not chunk:
                raise ValueError("Se interrumpió la lectura del respaldo.")
            size -= len(chunk)
            output.write(cipher.update(chunk))
        try:
            output.write(cipher.finalize_with_tag(stream.read(TAG_LENGTH)))
        except (InvalidTag, ValueError) as error:
            raise ValueError("Respaldo alterado o contraseña incorrecta.") from error
        output.seek(0)


def verify_archive(stream, destination=None):
    with ZipFile(stream) as archive:
        records = json.loads(archive.read(MANIFEST))
        names = archive.namelist()
        if len(set(names)) != len(names) or set(names) != {MANIFEST, *records}:
            raise ValueError("El contenido difiere del inventario.")
        for name, record in records.items():
            if not any(name.startswith(prefix + "/") for prefix in DATA_FOLDERS):
                raise ValueError("El respaldo contiene una ruta no autorizada.")
            if archive.getinfo(name).file_size != record["bytes"]:
                raise ValueError("El tamaño de una entrada no coincide.")
            if not destination:
                checksum = hashlib.sha256()
                with archive.open(name) as stream_entry:
                    for chunk in iter(lambda: stream_entry.read(CHUNK), b""):
                        checksum.update(chunk)
                if checksum.hexdigest() != record["sha256"]:
                    raise ValueError("Cambió un archivo durante el respaldo.")
            if destination:
                target = inside(destination, name)
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(name) as source, target.open("xb") as output:
                    shutil.copyfileobj(source, output, CHUNK)
                if digest(target) != record["sha256"]:
                    raise ValueError("Una entrada restaurada no coincide con la huella esperada.")
        return records


def save_copy(space, target, password):
    """Verificar una copia nueva antes de publicarla. Nunca sustituir el último respaldo."""
    separate(space.root, target)
    separate(PROGRAM, target)
    if target.exists() or not target.parent.is_dir():
        raise ValueError("Elegí un nombre nuevo en un destino de respaldo conectado.")
    records = inventory(space)
    if shutil.disk_usage(target.parent).free < sum(item["bytes"] for item in records.values()) + CHUNK:
        raise ValueError("Falta espacio para la copia de seguridad.")
    with tempfile.TemporaryDirectory(dir=target.parent) as temporary:
        pending = Path(temporary) / "copia"
        with tempfile.TemporaryFile() as plain:
            with ZipFile(plain, "w", compression=ZIP_DEFLATED) as archive:
                for name in records:
                    archive.write(inside(space.root, name), name)
                archive.writestr(MANIFEST, json.dumps(records))
            with pending.open("xb") as output:
                encrypt(plain, output, password)
        with tempfile.TemporaryFile() as checked:
            decrypt(pending, checked, password)
            if verify_archive(checked) != records or inventory(space) != records:
                raise ValueError("Los documentos cambiaron durante el respaldo. Reintentar.")
        target.hardlink_to(pending)
    return records


def stamp(space, name):
    path = inside(space.private, "respaldos.json")
    write_json(path, {**read_json(path, {}), name: datetime.now(timezone.utc).isoformat()})


def backup(space, target, password):
    with exclusive(space.private / "escritura.lock"):
        records = save_copy(space, target, password)
        stamp(space, "ultima_copia")
        return len(records)


def restore(source, destination, password, program=PROGRAM):
    """Restaurar a una carpeta nueva, sin cambiar la configuración activa."""
    separate(source, destination)
    separate(program, destination)
    if destination.exists() or not destination.parent.is_dir():
        raise ValueError("Elegí una carpeta de restauración nueva en una unidad disponible.")
    with tempfile.TemporaryFile() as plain, tempfile.TemporaryDirectory(dir=destination.parent) as staging:
        decrypt(source, plain, password)
        restored = Workspace(Path(staging) / "datos")
        restored.cases.mkdir(parents=True)
        records = verify_archive(plain, restored.root)
        if inventory(restored) != records:
            raise ValueError("Restauración incompleta. Se conserva la configuración anterior.")
        stamp(restored, "ultima_restauracion")
        restored.root.rename(destination)
    return len(records)


def migrate(program, destination, target, password):
    """Reanudar copias verificando cada archivo. Conmutar solo si ambas raíces coinciden."""
    source = workspace(program)
    separate(source.root, destination)
    separate(program, destination)
    separate(target, destination)
    destination = destination.resolve()
    if not destination.parent.is_dir():
        raise ValueError("Comprobar que el destino de la migración está disponible.")
    with exclusive(source.private / "escritura.lock"):
        preview(source)
        config = configuration(program)
        journal = source.private / "migracion.json"
        pending = read_json(journal, {})
        if pending:
            if pending["destino"] != str(destination) or pending["respaldo"] != str(target.resolve()):
                raise ValueError("Retomar la migración con los destinos originales.")
            with tempfile.TemporaryFile() as plain:
                decrypt(target, plain, password)
                records = verify_archive(plain)
            if records != inventory(source):
                raise ValueError("La fuente cambió. Revisá la copia y reiniciá la simulación.")
        else:
            if destination.exists():
                raise ValueError("Usá una carpeta nueva. No se combinarán expedientes.")
            records = save_copy(source, target, password)
            write_json(journal, {"destino": str(destination), "respaldo": str(target.resolve())})
        current = Workspace(destination)
        current.cases.mkdir(parents=True, exist_ok=True)
        for name, record in records.items():
            new = inside(destination, name)
            if new.exists():
                if digest(new) != record["sha256"]:
                    raise ValueError("Un archivo del destino ya tiene otros cambios.")
                continue
            new.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=new.parent) as temporary:
                staged = Path(temporary) / "copia"
                shutil.copyfile(inside(source.root, name), staged)
                if digest(staged) != record["sha256"]:
                    raise ValueError("La copia no coincide. Retomar la migración.")
                new.hardlink_to(staged)
        if inventory(current) != records or inventory(source) != records:
            raise ValueError("La migración no coincide con el respaldo.")
        validate_references(current, records)
        stamp(current, "ultima_copia")
        write_json(
            config, {**read_json(config, {}), "datos": str(destination), "datos_anteriores": str(source.root)}
        )
        journal.unlink()
        return len(records)


def revert(program):
    current = workspace(program)
    config = configuration(program)
    settings = read_json(config, {})
    if not settings.get("datos_anteriores"):
        raise ValueError("No hay una ubicación previa registrada.")
    prior = Workspace(Path(settings["datos_anteriores"]))
    with exclusive(current.private / "escritura.lock"):
        if not prior.cases.is_dir() or inventory(prior) != inventory(current):
            raise ValueError("Hay cambios posteriores. No se revertirá sin conciliarlos.")
        if prior.root == program and not (program / "instalacion.json").exists():
            config.unlink()
        else:
            settings.pop("datos_anteriores")
            write_json(config, {**settings, "datos": str(prior.root)})
