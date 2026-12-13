"""Valida, versiona y publica el trabajo autorizado del repositorio."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
AUTHORIZED_REPOSITORY = "guidomodarelli/Multitas"
AUTHORIZED_URLS = {
    f"{prefix}{AUTHORIZED_REPOSITORY}{suffix}"
    for prefix in ("git@github.com:", "ssh://git@github.com/", "https://github.com/")
    for suffix in ("", ".git")
}
GIT_ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")
GIT_ENV.setdefault("GIT_SSH_COMMAND", "ssh -o BatchMode=yes")
CHECKS = (
    (".agents/scripts/verificar_rutas.py",),
    (".agents/scripts/verificar_paridad.py",),
    (".agents/scripts/verificar_escritos.py",),
    ("-m", "unittest", "discover", "-s", ".agents/tests", "-q"),
)


def git(*args, check=True, timeout=45):
    return subprocess.run(
        ("git", *args), cwd=ROOT, env=GIT_ENV, check=check, timeout=timeout,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )


def value(*args):
    return git(*args).stdout.strip()


def git_path(name):
    return ROOT / value("rev-parse", "--git-path", name)


def dirty():
    return bool(value("status", "--porcelain", "--untracked-files=normal"))


def validate():
    for args in CHECKS:
        result = subprocess.run(
            (sys.executable, "-X", "utf8", *args), cwd=ROOT, capture_output=True,
            text=True, encoding="utf-8", errors="replace", timeout=60,
        )
        if result.returncode:
            detail = (result.stdout + result.stderr).strip()
            raise RuntimeError(f"Falló {' '.join(args)}.\n{detail[-3000:]}")


def is_authorized_origin(urls):
    """Indica si `origin` apunta a una sola URL del repositorio autorizado.

    Args:
        urls: URLs que devuelve `git remote get-url --all origin`, de fetch o de push.

    Returns:
        `True` solo si hay exactamente una URL y es del repositorio autorizado.
    """
    return len(urls) == 1 and urls[0] in AUTHORIZED_URLS


def publish():
    for flags in ((), ("--push",)):
        urls = value("remote", "get-url", *flags, "--all", "origin").splitlines()
        if not is_authorized_origin(urls):
            raise RuntimeError("Push pendiente: origin no corresponde al repositorio autorizado.")

    git("fetch", "--no-tags", "origin", "refs/heads/master:refs/remotes/origin/master")
    if git("merge-base", "--is-ancestor", "refs/remotes/origin/master", "HEAD", check=False).returncode:
        raise RuntimeError("Push pendiente: hay cambios remotos que deben integrarse primero.")
    if value("rev-parse", "HEAD") == value("rev-parse", "refs/remotes/origin/master"):
        return ""
    git("push", "origin", "HEAD:refs/heads/master")
    return f"Push completado en origin/master ({value('rev-parse', '--short', 'HEAD')})."


def version(pending):
    if git("symbolic-ref", "--quiet", "HEAD", check=False).stdout.strip() != "refs/heads/master":
        return ("Versionado omitido: la rama actual no es master.", False) if pending else ("", True)
    if any(git_path(item).exists() for item in
           ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply", "sequencer")):
        raise RuntimeError("Versionado pendiente: hay una operación de Git en curso.")
    if not dirty() and value("rev-parse", "HEAD") == value("rev-parse", "refs/remotes/origin/master"):
        return ("La rama está al día con la referencia local de origin/master." if pending else "", True)

    messages = []
    lock = git_path("versionar-cambios.lock")
    lock.mkdir()
    try:
        validate()
        if dirty():
            git("add", "-A", "--", ".")
            if git("diff", "--cached", "--quiet", check=False).returncode == 1:
                title = "Versiona los cambios pendientes del proyecto" if pending else "Versiona los cambios del turno"
                git("commit", "-m", title, "-m", "Guarda los archivos del proyecto tras completar sus verificaciones.")
                messages.append(f"Commit local {value('rev-parse', '--short', 'HEAD')}.")
        if dirty():
            raise RuntimeError("Push pendiente: quedaron cambios en el árbol de trabajo.")
        messages.append(publish())
    except (RuntimeError, subprocess.SubprocessError) as exc:
        messages.append(error_message(exc))
        return "\n".join(filter(None, messages)), False
    finally:
        lock.rmdir()
    return "\n".join(filter(None, messages)), True


def auto_version():
    event = json.load(sys.stdin)
    session = event.get("session_id")
    if not session:
        return ""
    key = hashlib.sha256(session.encode()).hexdigest()
    marker = git_path(f"versionado-turno-{key}")
    if event.get("hook_event_name") == "UserPromptSubmit":
        marker.unlink(missing_ok=True)
        if (event.get("permission_mode") != "plan"
                and git("config", "--bool", "versionado.automatico", check=False).stdout.strip() != "false"
                and not dirty()):
            marker.touch()
        return ""
    if event.get("hook_event_name") != "Stop" or not marker.exists():
        return ""
    marker.unlink()
    if (event.get("permission_mode") == "plan" or event.get("stop_hook_active")
            or git("config", "--bool", "versionado.automatico", check=False).stdout.strip() == "false"):
        return ""
    message, _ = version(pending=False)
    return message


def error_message(exc):
    if isinstance(exc, subprocess.CalledProcessError):
        return f"Falló git {exc.cmd[1]}. {(exc.stderr or '').strip()[-700:]}"
    return str(exc)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--hook", action="store_true")
    mode.add_argument("--pendientes", action="store_true")
    args = parser.parse_args()
    ok = True
    try:
        message, ok = (auto_version(), True) if args.hook else version(pending=True)
    except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as exc:
        message, ok = error_message(exc), False
    if args.hook:
        if message:
            print(json.dumps({"systemMessage": message}))
        return 0
    if message:
        print(message, file=sys.stdout if ok else sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
