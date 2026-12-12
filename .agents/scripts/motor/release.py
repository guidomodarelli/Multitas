"""Paquetes privados firmados. Nunca ejecutar un archivo antes de verificar todo el inventario."""

import base64
import http.client
import json
import os
import platform as system_platform
import sys
import re
import shutil
import subprocess
import tempfile
from threading import Lock
import urllib.error
import urllib.request
from contextlib import nullcontext
from datetime import datetime, timezone
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from .constants import CASES, ENGINE_VERSION, PRIVATE_DIRECTORY_MODE, SCHEMA
from .locking import exclusive
from .storage import Workspace, digest, inside, protect_private_directory, read_json, write_json
from .territories import catalog

MAC_TARGETS = {"arm64": "macos-arm64", "x86_64": "macos-x64"}


def runtime_platform(system, machine):
    """Seleccionar el paquete del proceso actual, también bajo traducción de arquitectura."""
    if system == "darwin":
        if machine not in MAC_TARGETS:
            raise ValueError(f"Arquitectura de macOS sin intérprete compatible: {machine}")
        return MAC_TARGETS[machine]
    return "windows-x64" if system == "win32" else "linux-x64"


PLATFORM = runtime_platform(sys.platform, system_platform.machine())
MANIFEST = "inventario.json"
SIGNATURE = "firma.ed25519"
DESCRIPTOR = "instalacion.json"
CONFIG = "configuracion.json"
DEFAULT_DATA = "datos"
INSTALL_LOCK = "instalacion.lock"
WRITE_LOCK = "escritura.lock"
VERSIONS = "versiones"
PREPARATION = "preparacion"
LEGACY_EXTRACTION = re.compile(r"tmp[a-z0-9_]{8}")
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
MAX_PACKAGE = 512 * 1024 * 1024
MAX_UNPACKED = 1024 * 1024 * 1024
RUNTIME_PATH = {target: "runtime/bin/python3.13" for target in ("linux-x64", *MAC_TARGETS.values())}
RUNTIME_PATH["windows-x64"] = "runtime/python.exe"
ENTRY_POINT = ".agents/scripts/escritorio.py"
CHUNK = 1024 * 1024


class InstallAttempt:
    """Cancelar solo hasta el instante previo al cambio atómico de versión."""

    def __init__(self):
        self.gate = Lock()
        self.cancelled = False
        self.publishing = False

    def cancel(self):
        with self.gate:
            if self.publishing:
                return False
            self.cancelled = True
            return True

    def check(self, *, publishing=False):
        with self.gate:
            if self.cancelled:
                raise ValueError("Instalación cancelada. Podés reintentar sin perder la versión anterior.")
            if publishing:
                self.publishing = True


def check_capacity(required, available):
    """Reservar un margen para los metadatos antes de abrir cualquier archivo de salida."""
    if required > MAX_UNPACKED or available < required + CHUNK:
        raise ValueError("Espacio insuficiente para instalar sin tocar la versión activa.")


def verify_signature(key, signature, message):
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(key, validate=True)).verify(signature, message)
    except (ValueError, InvalidSignature) as error:
        raise ValueError("Firma inválida. Solicitá otra descarga al distribuidor.") from error


def validate_manifest(data, platform):
    if (
        data.get("esquema") != SCHEMA
        or data.get("motor") != ENGINE_VERSION
        or data.get("plataforma") != platform
        or not VERSION.fullmatch(data.get("version", ""))
    ):
        raise ValueError("Plataforma, motor o versión incompatible.")
    files = data.get("archivos", {})
    if not {DESCRIPTOR, ENTRY_POINT, RUNTIME_PATH[platform], "AGENTS.md"} <= files.keys():
        raise ValueError("Paquete sin los componentes de arranque.")
    if len({name.casefold() for name in files}) != len(files):
        raise ValueError("Rutas incompatibles con Windows.")
    return files


def unpack(package, destination, key, platform=PLATFORM, *, attempt=None):
    if package.stat().st_size > MAX_PACKAGE:
        raise ValueError("El paquete excede el límite del instalador.")
    try:
        with ZipFile(package) as archive:
            if archive.getinfo(MANIFEST).file_size > 4 * CHUNK or archive.getinfo(SIGNATURE).file_size != 64:
                raise ValueError("Inventario o firma con formato inesperado.")
            manifest = archive.read(MANIFEST)
            verify_signature(key, archive.read(SIGNATURE), manifest)
            data = json.loads(manifest)
            files = validate_manifest(data, platform)
            names = archive.namelist()
            if len(set(names)) != len(names) or set(names) != {MANIFEST, SIGNATURE, *files}:
                raise ValueError("Hay archivos ajenos al inventario firmado.")
            total = sum(info.file_size for info in archive.infolist())
            check_capacity(total, shutil.disk_usage(destination).free)
            for name, expected in files.items():
                if attempt:
                    attempt.check()
                target = inside(destination, name)
                target.parent.mkdir(exist_ok=True, parents=True)
                with archive.open(name) as source, target.open("xb") as output:
                    shutil.copyfileobj(source, output, CHUNK)
                if digest(target) != expected:
                    raise ValueError("Una huella del paquete no coincide.")
                if name == RUNTIME_PATH[platform]:
                    target.chmod(0o700)
            (destination / MANIFEST).write_bytes(manifest)
            (destination / SIGNATURE).write_bytes(archive.read(SIGNATURE))
    except (BadZipFile, KeyError) as error:
        raise ValueError("Paquete incompleto o alterado. Descargalo de nuevo.") from error
    check_resources(destination, data, key)
    return data


def check_resources(program, data, key):
    actual = catalog(program / ".agents")
    if not actual or {name: module["version"] for name, module in actual.items()} != data["modulos"]:
        raise ValueError("El catálogo instalado difiere del declarado.")
    info = read_json(program / DESCRIPTOR)
    if info.get("clave_publica") != key or info.get("version") != data["version"]:
        raise ValueError("El descriptor tiene otra versión o un firmante no autorizado.")


def verify_installed(program, key):
    raw = inside(program, MANIFEST).read_bytes()
    verify_signature(key, inside(program, SIGNATURE).read_bytes(), raw)
    data = json.loads(raw)
    for name, expected in validate_manifest(data, PLATFORM).items():
        if digest(inside(program, name)) != expected:
            raise ValueError("Se detectaron cambios en el programa. Recuperá una copia firmada.")
    check_resources(program, data, key)
    return data


def smoke_test(program):
    """Abrir el intérprete del artefacto y comprobar sus dependencias sin consultar servicios."""
    result = subprocess.run(
        [str(program / RUNTIME_PATH[PLATFORM]), "-I", "-B", str(program / ENTRY_POINT), "--comprobar"],
        cwd=program,
        capture_output=True,
        timeout=60,
        check=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if result.returncode or b"MARGEN_OK" not in result.stdout:
        raise ValueError("Falló la prueba de arranque. Se conserva la versión anterior.")


def protect_upgrade(program):
    """Completar la protección durante la activación iniciada por un instalador anterior."""
    if os.name != "posix" or program.parent.name != VERSIONS or not VERSION.fullmatch(program.name):
        return
    root = program.parent.parent
    config = read_json(inside(root, CONFIG), {})
    if not config.get("activa") or config["activa"] == program.name:
        return
    # --comprobar corre después de extraer y antes de cambiar la versión.
    # El instalador previo no establecía los permisos del programa nuevo ni de los datos.
    signed = verify_installed(program, config.get("clave_publica", ""))
    if signed["version"] != program.name:
        raise ValueError("La carpeta de actualización no coincide con la versión firmada.")
    protect_private_directory(program, managed=True)
    if config.get("datos") == str(root / DEFAULT_DATA):
        protect_private_directory(inside(root, DEFAULT_DATA), managed=True)


def version_tuple(value):
    return tuple(int(component) for component in value.split("."))


def download(url, destination, expected, opener=urllib.request.urlopen, *, attempt=None):
    """Conservar la parte descargada para reintentar. No guardar la URL privada en los registros."""
    if not url.startswith("https://") or not re.fullmatch("[0-9a-f]{64}", expected):
        raise ValueError("Descarga sin origen HTTPS o huella de distribución.")
    temporary = destination.with_suffix(".parcial")
    offset = temporary.stat().st_size if temporary.exists() else 0
    request = urllib.request.Request(url, headers={"Range": f"bytes={offset}-"} if offset else {})
    try:
        with opener(request, timeout=25) as response:
            if not response.geturl().startswith("https://"):
                raise ValueError("Redirección de descarga insegura.")
            resume = response.status == 206
            total = offset if resume else 0
            length = response.headers.get("Content-Length")
            target_size = total + int(length) if length and length.isdecimal() else None
            if resume:
                bounds = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", response.headers.get("Content-Range", ""))
                if not bounds or int(bounds[1]) != offset or not offset <= int(bounds[2]) < int(bounds[3]):
                    raise ValueError("El servidor no confirmó la posición de la descarga.")
                target_size = int(bounds[3])
            if target_size is not None and target_size > MAX_PACKAGE:
                raise ValueError("Descarga demasiado grande.")
            with temporary.open("ab" if resume else "wb") as output:
                for chunk in iter(lambda: response.read(CHUNK), b""):
                    if attempt:
                        attempt.check()
                    total += len(chunk)
                    if total > MAX_PACKAGE:
                        raise ValueError("Descarga demasiado grande.")
                    output.write(chunk)
            if target_size is not None and total < target_size:
                raise ValueError("La descarga se interrumpió. Se guardó el avance para reintentar.")
    except (OSError, http.client.IncompleteRead) as error:
        raise ValueError("La descarga se interrumpió. Revisá la conexión y reintentá.") from error
    if digest(temporary) != expected:
        temporary.unlink()
        raise ValueError("La descarga no coincide con su huella. Reintentá desde el inicio.")
    temporary.replace(destination)


def verify_bulletin(bulletin, key):
    """La huella del instalador y del paquete de actualización se firman juntas."""
    metadata = {name: value for name, value in bulletin.items() if name != "firma"}
    raw = json.dumps(metadata, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    verify_signature(key, base64.b64decode(bulletin.get("firma", ""), validate=True), raw)
    if (
        metadata.get("plataforma") != PLATFORM
        or not VERSION.fullmatch(metadata.get("version", ""))
        or not all(re.fullmatch("[0-9a-f]{64}", metadata.get(name, "")) for name in ("paquete", "instalador"))
    ):
        raise ValueError("El catálogo de actualizaciones no es compatible con este equipo.")
    return bulletin


class Installation:
    """La activación es el reemplazo atómico de un único archivo de configuración."""

    def __init__(self, root, public_key):
        self.root = root.resolve()
        self.key = public_key

    @property
    def settings(self):
        return read_json(self.root / CONFIG, {})

    @property
    def active(self):
        version = self.settings.get("activa")
        return inside(self.root, f"{VERSIONS}/{version}") if version else None

    def data_status(self, config=None):
        """Informar la ruta elegida aun sin la unidad. Solo la instalación inicial admite una carpeta nueva."""
        config = self.settings if config is None else config
        if not config.get("datos"):
            return self.root / DEFAULT_DATA, True
        root = Path(config["datos"])
        try:
            available = root.is_absolute() and (root / CASES).is_dir()
        except OSError:
            # Una unidad extraíble o de red puede fallar incluso al consultar si existe.
            available = False
        return root, available

    @property
    def space(self):
        root, available = self.data_status()
        if not available:
            raise ValueError("Datos privados inaccesibles. Reconectá la unidad o restaurá un respaldo.")
        return Workspace(root.resolve())

    def prepare_local_data(self, config, space):
        """Preparar únicamente el directorio propio antes de que el bloqueo cree sus padres."""
        configured = config.get("datos")
        if configured and Path(configured) != self.root / DEFAULT_DATA:
            return
        local = inside(self.root, DEFAULT_DATA)
        if local != space.root:
            raise ValueError("Cambió la ubicación de los datos. Revisala antes de instalar.")
        local.mkdir(mode=PRIVATE_DIRECTORY_MODE, exist_ok=True)
        # Si otro proceso inició la primera instalación, el bloqueo debe decidir
        # el acceso antes de inspeccionar un directorio aún sin configurar.
        if not configured and inside(space.private, WRITE_LOCK).is_file():
            return
        protect_private_directory(local, managed=bool(configured))

    def activate(self, program, config, data, space, *, attempt=None):
        smoke_test(program)
        space.cases.mkdir(parents=True, exist_ok=True)
        with os.scandir(space.cases) as entries:
            next(entries, None)
        active = config.get("activa")
        if active and active != data["version"]:
            config["anterior"] = active
        config.update(
            datos=str(space.root),
            activa=data["version"],
            clave_publica=self.key,
            ultima_instalacion=datetime.now(timezone.utc).isoformat(),
        )
        if attempt:
            attempt.check(publishing=True)
        write_json(self.root / CONFIG, config)
        return data

    def install(self, package, *, attempt=None):
        self.root.mkdir(mode=PRIVATE_DIRECTORY_MODE, parents=True, exist_ok=True)
        with exclusive(self.root / INSTALL_LOCK):
            config = self.settings
            if config.get("clave_publica", self.key) != self.key:
                raise ValueError("Esta instalación pertenece a otro firmante.")
            space = self.space
            versions = inside(self.root, VERSIONS)
            versions.mkdir(exist_ok=True)
            # Una terminación forzada puede impedir la limpieza del temporal.
            # Separarlo de las versiones instaladas y conservar el mismo volumen.
            preparation = inside(self.root, PREPARATION)
            preparation.mkdir(exist_ok=True)
            with tempfile.TemporaryDirectory(dir=preparation) as temporary:
                staging = Path(temporary)
                program = staging / "programa"
                program.mkdir(mode=PRIVATE_DIRECTORY_MODE)
                data = unpack(package, program, self.key, attempt=attempt)
                version = data["version"]
                if self.active and version_tuple(config["activa"]) > version_tuple(version):
                    raise ValueError("Para volver a una versión previa usá la restauración confirmada.")
                target = inside(versions, version)
                self.prepare_local_data(config, space)
                with exclusive(space.private / WRITE_LOCK):
                    if not config.get("datos"):
                        protect_private_directory(space.root, managed=False)
                    if target.exists():
                        installed = verify_installed(target, self.key)
                        if installed != data:
                            raise ValueError("La versión ya existe con otro contenido.")
                    else:
                        program.rename(target)
                    try:
                        return self.activate(target, config, data, space, attempt=attempt)
                    except (ValueError, OSError, subprocess.SubprocessError):
                        if target != self.active and not program.exists():
                            target.rename(program)
                        raise

    def rollback(self, confirm_withdrawn=False):
        with exclusive(self.root / INSTALL_LOCK), exclusive(self.space.private / WRITE_LOCK):
            config = self.settings
            previous = config.get("anterior")
            if not previous:
                raise ValueError("No hay una versión anterior disponible.")
            target = inside(self.root, f"{VERSIONS}/{previous}")
            data = verify_installed(target, self.key)
            if not confirm_withdrawn:
                raise ValueError(
                    "La versión anterior puede contener reglas retiradas. Confirmá la revisión de su cobertura."
                )
            return self.activate(target, config, data, self.space)

    def consult(self, url):
        """Aceptar metadatos firmados sin almacenar un enlace que pueda contener credenciales."""
        if not url.startswith("https://"):
            raise ValueError("La consulta de versiones requiere HTTPS.")
        with exclusive(self.root / INSTALL_LOCK):
            config = self.settings
            config["ultima_consulta"] = datetime.now(timezone.utc).isoformat()
            try:
                with urllib.request.urlopen(url, timeout=12) as response:
                    if not response.geturl().startswith("https://"):
                        raise ValueError("Origen de actualización no seguro.")
                    bulletin = json.loads(response.read(CHUNK))
                result = verify_bulletin(bulletin, self.key)
            except OSError as error:
                config["conexion"] = "sin conexión al canal de actualizaciones"
                write_json(self.root / CONFIG, config)
                raise ValueError("Sin conexión al canal. No se pudo comprobar la versión vigente.") from error
            config["conexion"] = "consulta verificada"
            write_json(self.root / CONFIG, config)
            return result

    def update(self, url, bulletin, *, attempt=None):
        info = verify_bulletin(bulletin, self.key)
        target = inside(self.root, "descargas/" + info["paquete"] + ".margen")
        target.parent.mkdir(exist_ok=True)
        with exclusive(self.root / "descarga.lock"):
            if not target.exists() or digest(target) != info["paquete"]:
                download(url, target, info["paquete"], attempt=attempt)
            return self.install(target, attempt=attempt)

    def restore_backup(self, archive, destination, password):
        """Descifrar y verificar en otra unidad sin activar los datos ni abrir la versión anterior."""
        from .backups import restore

        if not archive.is_absolute() or not destination.is_absolute():
            raise ValueError("Indicá las rutas completas del respaldo y de la nueva carpeta.")
        with exclusive(self.root / INSTALL_LOCK):
            previous, _ = self.data_status()
            target = destination.resolve()
            if target.is_relative_to(previous) or previous.is_relative_to(target):
                raise ValueError("Elegí una carpeta nueva fuera de los datos activos.")
            return restore(archive, destination, password, program=self.root)

    def use_restored(self, location):
        """Validar y bloquear la copia antes de sustituir el puntero, incluso sin la unidad original."""
        from .backups import preview

        selected = Workspace(location.resolve())
        if (
            not location.is_absolute()
            or selected.root.is_relative_to(self.root)
            or self.root.is_relative_to(selected.root)
            or not selected.cases.is_dir()
            or not selected.private.is_dir()
        ):
            raise ValueError("Elegí una restauración independiente de la aplicación.")
        with exclusive(self.root / INSTALL_LOCK):
            config = self.settings
            previous, available = self.data_status(config)
            if selected.root.is_relative_to(previous) or previous.is_relative_to(selected.root):
                raise ValueError("Elegí una restauración independiente de la ubicación activa.")
            # exclusive crea sus carpetas. Nunca invocarlo sobre una unidad desconectada.
            prior_lock = (
                exclusive(inside(Workspace(previous).private, WRITE_LOCK))
                if available and config.get("datos")
                else nullcontext()
            )
            with prior_lock, exclusive(inside(selected.private, WRITE_LOCK)):
                report = read_json(inside(selected.private, "respaldos.json"), {})
                if not report.get("ultima_restauracion"):
                    raise ValueError("Restaurá y verificá primero una copia independiente.")
                preview(selected)
                config.update(datos=str(selected.root), datos_anteriores=str(previous))
                write_json(self.root / CONFIG, config)

    def uninstall(self):
        """Solo desde el asistente externo. Rechazar versiones con originales no clasificados."""
        with exclusive(self.root / INSTALL_LOCK), exclusive(self.space.private / WRITE_LOCK):
            versions = inside(self.root, VERSIONS)
            plans = {}
            for folder in versions.iterdir():
                # Hasta 1.7.1 se extraía dentro de versiones/tmp________/programa.
                # Omitir esos restos sin ejecutarlos ni eliminar contenido desconocido.
                if (
                    LEGACY_EXTRACTION.fullmatch(folder.name)
                    and folder.is_dir()
                    and not folder.is_symlink()
                    and inside(folder, "programa").is_dir()
                    and all(child.name == "programa" for child in folder.iterdir())
                ):
                    continue
                if not VERSION.fullmatch(folder.name) or folder.is_symlink():
                    raise ValueError(
                        "Hay contenido no reconocido en las versiones. Revisalo antes de quitar la aplicación."
                    )
                files = verify_installed(folder, self.key)["archivos"]
                owned = set(files) | {MANIFEST, SIGNATURE}
                if any(
                    entry.is_symlink()
                    or (entry.is_file() and entry.relative_to(folder).as_posix() not in owned)
                    for entry in folder.rglob("*")
                ):
                    raise ValueError("Guardá los archivos agregados al programa antes de desinstalar.")
                plans[folder] = owned
            config = self.settings
            config.pop("activa", None)
            config.pop("anterior", None)
            write_json(self.root / CONFIG, config)
            for folder, names in plans.items():
                for name in names:
                    inside(folder, name).unlink()
                for entry in sorted(folder.rglob("*"), reverse=True):
                    if entry.is_dir():
                        entry.rmdir()
                folder.rmdir()

    def diagnostics(self):
        config = self.settings
        return {
            "plataforma": PLATFORM,
            "motor": ENGINE_VERSION,
            "version": config.get("activa"),
            "anterior": config.get("anterior"),
            "ultima_instalacion": config.get("ultima_instalacion"),
            "ultima_consulta": config.get("ultima_consulta"),
            "conexion": config.get("conexion", "sin comprobar"),
        }
