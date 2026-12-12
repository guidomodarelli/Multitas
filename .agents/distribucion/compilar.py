"""Constructor interno de paquetes de ensayo. No se incluye en las instalaciones."""

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
from motor.constants import PROGRAM, SCHEMA, ENGINE_VERSION
from motor.release import DESCRIPTOR, MANIFEST, SIGNATURE, VERSION, RUNTIME_PATH
from motor.storage import inside, digest, read_json
from motor.territories import catalog

TRUSTED = read_json(HERE / "dependencias.json")
SOURCES = read_json(HERE / "archivos.json")
PROHIBITED = re.compile(
    r"(?i)(?:BEGIN .*PRIVATE KEY|gh[pousr]_[a-z0-9]{25,}|sk-[a-z0-9]{30,}|/home/[^/]+/|github\.com/guidomodarelli|(?:\d{2,3}-\d{3}-\d{6,}-\d)(?<!00-000-00000001-0))"
)
LINUX_STDLIB = "lib/python3.13/"


def approved_files(root=PROGRAM):
    """Rechazar incluso un cambio en una plantilla aprobada hasta su revisión para distribución."""
    for name, checksum in SOURCES.items():
        source = inside(root, name)
        content = source.read_bytes().replace(b"\r\n", b"\n") if source.is_file() else b""
        if hashlib.sha256(content).hexdigest() != checksum:
            raise ValueError(f"Revisar autorización y huella de {name}.")
        if PROHIBITED.search(content.decode("utf-8")):
            raise ValueError(f"Revisar posibles datos privados en {name}.")
        destination = {
            ".agents/distribucion/instrucciones.md": "AGENTS.md",
            ".agents/distribucion/entorno-cliente.md": ".agents/rules/entorno.md",
        }.get(name, name)
        yield destination, content


def wheel_files(path, checksum, packages, selection=None):
    """Copiar solo las entradas autorizadas de los wheels con datos fuera de site-packages."""
    if digest(path) != checksum:
        raise ValueError(f"Dependencia alterada. Revisar {path.name}.")
    with ZipFile(path) as distribution:
        if selection is not None:
            for member, destination in selection.items():
                yield "runtime/" + destination, distribution.read(member)
            return
        for name in distribution.namelist():
            if not name.endswith("/"):
                yield packages + name, distribution.read(name)


def runtime_files(platform, runtime, wheel_directory):
    """Solo intérprete y bibliotecas de una distribución limpia, con huellas fijadas."""
    pins = TRUSTED[platform]
    if platform == "windows-x64":
        if digest(runtime) != pins["python"]:
            raise ValueError("El ZIP de Python no coincide con la versión de publicación.")
        with ZipFile(runtime) as library:
            for name in library.namelist():
                content = library.read(name)
                if name == "python314._pth":
                    content = b"python314.zip\n.\nLib/site-packages\n../.agents/scripts\n"
                yield "runtime/" + name, content
        packages = "runtime/Lib/site-packages/"
    else:
        if digest(runtime / "bin/python3.13") != pins["python"]:
            raise ValueError("Intérprete Linux inesperado.")
        for name, expected in pins["biblioteca"].items():
            path = inside(runtime, name)
            if digest(path) != expected:
                raise ValueError("La biblioteca de Python difiere de la distribución revisada.")
            yield "runtime/" + name, path.read_bytes()
        packages = "runtime/" + LINUX_STDLIB + "site-packages/"
    for wheel, checksum in pins["wheels"].items():
        path = inside(wheel_directory, wheel)
        selection = pins.get("seleccion", {}).get(wheel)
        yield from wheel_files(path, checksum, packages, selection)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def build(package, version, platform, private_key, runtime, program=PROGRAM):
    if not VERSION.fullmatch(version) or platform not in RUNTIME_PATH:
        raise ValueError("Seleccioná versión y plataforma compatibles.")
    key = base64.b64encode(private_key.public_key().public_bytes_raw()).decode("ascii")
    files = {}
    info = {
        "esquema": SCHEMA,
        "motor": ENGINE_VERSION,
        "plataforma": platform,
        "version": version,
        "modulos": {key: item["version"] for key, item in catalog(program / ".agents").items()},
        "archivos": files,
    }
    with ZipFile(package, "x", compression=ZIP_DEFLATED, compresslevel=6) as archive:

        def add(name, content):
            if name in files or name in (MANIFEST, SIGNATURE) or "\\" in name or ".." in name.split("/"):
                raise ValueError("Entrada de distribución ambigua.")
            files[name] = hashlib.sha256(content).hexdigest()
            archive.writestr(name, content)

        for name, content in approved_files(program):
            add(name, content)
        for name, content in runtime:
            if not name.startswith("runtime/"):
                raise ValueError("Componente fuera del intérprete.")
            add(name, content)
        add("CLAUDE.md", b"@AGENTS.md\n")
        add(DESCRIPTOR, canonical({"clave_publica": key, "version": version, "canal": "ensayo"}))
        body = canonical(info)
        archive.writestr(MANIFEST, body)
        archive.writestr(SIGNATURE, private_key.sign(body))
    return info


def launcher(package, output, key, platform):
    """Vincular la firma del contenido al ejecutable. Ninguna clave privada se distribuye."""
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "inicio.go").write_bytes((HERE / "inicio.go").read_bytes())
        (root / "contenido.zip").write_bytes(package.read_bytes())
        public = base64.b64encode(key.public_key().public_bytes_raw()).decode()
        signature = base64.b64encode(key.sign(bytes.fromhex(digest(package)))).decode()
        options = f"-s -w -X main.publicKey={public} -X main.signature={signature}"
        if platform == "windows-x64":
            options += " -H=windowsgui"
        result = subprocess.run(
            ["go", "build", "-trimpath", "-ldflags", options, "-o", str(output.resolve()), "inicio.go"],
            cwd=root,
            env={**os.environ, "GOOS": platform.split("-")[0], "GOARCH": "amd64", "CGO_ENABLED": "0"},
            check=False,
        )
        if result.returncode:
            raise RuntimeError("No se pudo compilar el lanzador de ensayo.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plataforma", choices=RUNTIME_PATH)
    parser.add_argument("version")
    for name in ("interprete", "wheels", "destino", "clave"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.clave.resolve().is_relative_to(PROGRAM) or args.destino.resolve().is_relative_to(PROGRAM):
        parser.error("La clave y los derivados deben estar fuera del repositorio.")
    args.destino.mkdir(exist_ok=True, parents=True)
    key = Ed25519PrivateKey.from_private_bytes(args.clave.read_bytes())
    stem = args.destino / f"Margen-{args.version}-{args.plataforma}"
    package = Path(str(stem) + ".margen")
    output = Path(str(stem) + (".exe" if args.plataforma == "windows-x64" else ""))
    info = build(
        package,
        args.version,
        args.plataforma,
        key,
        runtime_files(args.plataforma, args.interprete, args.wheels),
    )
    launcher(package, output, key, args.plataforma)
    metadata = {
        "version": args.version,
        "plataforma": args.plataforma,
        "modulos": info["modulos"],
        "instalador": digest(output),
        "paquete": digest(package),
    }
    metadata["firma"] = base64.b64encode(key.sign(canonical(metadata))).decode()
    Path(str(stem) + ".json").write_bytes(canonical(metadata))
    print(json.dumps(metadata))


if __name__ == "__main__":
    main()
