"""Tests de los hooks compartidos por Claude Code y Codex, ejecutados con bash real."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from soporte import PROJECT_ROOT

BASH = shutil.which("bash")
HOOKS_DIRECTORY = PROJECT_ROOT / ".agents" / "hooks"


def run_bash(script, stdin="", extra_environment=None):
    environment = {**os.environ, **(extra_environment or {})}
    return subprocess.run(
        [BASH, "-c", script], input=stdin, capture_output=True, text=True, encoding="utf-8",
        cwd=PROJECT_ROOT, env=environment,
    )


@unittest.skipUnless(BASH, "bash no está disponible")
class JsonEscapeTest(unittest.TestCase):
    def test_text_with_windows_paths_quotes_and_newlines_becomes_valid_json(self):
        # Las barras de rutas de Windows (\f, \b) rompían el JSON del hook cuando se usaba printf %b.
        text = 'Ruta juzgados\\faltas-3\\bahia y "comillas"\nsegunda línea\ttab'
        result = run_bash(
            f'source "{HOOKS_DIRECTORY.as_posix()}/comun.sh"; printf \'{{"m":"%s"}}\' "$(json_escape "$TEXTO")"',
            extra_environment={"TEXTO": text},
        )
        self.assertEqual(json.loads(result.stdout)["m"], text.replace("\t", " "))


@unittest.skipUnless(BASH, "bash no está disponible")
class CommitGuardTest(unittest.TestCase):
    def run_guard(self, command):
        payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})
        return run_bash(f'bash "{(HOOKS_DIRECTORY / "verificar-antes-de-commit.sh").as_posix()}"', stdin=payload)

    def test_non_commit_commands_are_ignored_without_running_checks(self):
        for command in ("git status", "git log --grep commit", "git commit-tree abc", "echo hola"):
            with self.subTest(command=command):
                result = self.run_guard(command)
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stdout.strip(), "")


GIT = shutil.which("git")
GIT_IDENTITY = {
    "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.com",
}


@unittest.skipUnless(BASH and GIT, "bash o git no están disponibles")
class SyncWithRemoteTest(unittest.TestCase):
    """sincronizar-remoto.sh contra un remoto bare local: el clon "local" recibe commits que publica "otro"."""

    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)
        remote = self.directory / "remoto.git"
        self.git(self.directory, "init", "--quiet", "--bare", "--initial-branch=master", str(remote))
        self.local = self.directory / "local"
        self.other = self.directory / "otro"
        self.git(self.directory, "clone", "--quiet", str(remote), str(self.other))
        self.commit(self.other, "base.txt")
        self.git(self.directory, "clone", "--quiet", str(remote), str(self.local))

    def git(self, cwd, *arguments):
        environment = {**os.environ, **GIT_IDENTITY}
        return subprocess.run([GIT, *arguments], cwd=cwd, env=environment, capture_output=True, text=True, check=True)

    def commit(self, clone, file_name):
        (clone / file_name).write_text(file_name, encoding="utf-8")
        self.git(clone, "add", file_name)
        self.git(clone, "commit", "--quiet", "-m", file_name)
        self.git(clone, "push", "--quiet", "origin", "HEAD:master")

    def run_hook(self, event):
        script = (HOOKS_DIRECTORY / "sincronizar-remoto.sh").as_posix()
        result = run_bash(f'bash "{script}" {event}', stdin="{}", extra_environment={**GIT_IDENTITY, "CLAUDE_PROJECT_DIR": str(self.local)})
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["systemMessage"] if result.stdout.strip() else ""

    def test_actualizar_clon_antes_y_despues_de_migrar_datos_privados(self):
        """Dos avances reales contra el repositorio bare temporal, sin tocar el remoto del proyecto."""
        from soporte import require_modules
        require_modules("cryptography")
        from expediente import create_case
        from motor.backups import migrate
        from motor.review import approve, current_approval
        from motor.storage import digest, workspace

        shutil.copyfile(PROJECT_ROOT / ".gitignore", self.other / ".gitignore")
        self.git(self.other, "add", ".gitignore")
        self.git(self.other, "commit", "--quiet", "-m", "Resguardar la configuración privada")
        self.git(self.other, "push", "--quiet", "origin", "HEAD:master")
        path, _ = create_case(self.local)
        original = path.parent / "aviso.txt"
        proof = digest(original)
        approve(path)
        self.assertIn("actualizada", self.run_hook("UserPromptSubmit"))
        self.assertEqual(digest(original), proof)
        self.assertTrue(current_approval(path.parent))
        self.git(self.local, "add", str(path.relative_to(self.local)), str(original.relative_to(self.local)),
                 str((path.parent / "analisis.md").relative_to(self.local)))
        self.git(self.local, "commit", "--quiet", "-m", "Archivo sintético existente antes de migrar")
        destination = self.directory / "privado"
        migrate(self.local, destination, self.directory / "archivo.copia", "clave exclusivamente sintética")
        migrated = destination / path.parent.relative_to(self.local)
        self.assertTrue(current_approval(migrated))
        updated = migrated.parent / "00-000-00000002-0"
        updated.mkdir()
        (updated / "acta.pdf").write_bytes(b"nuevo documento sintetico")
        (migrated / "descargo.docx").write_bytes(b"edicion local")
        self.assertEqual(self.git(self.local, "status", "--porcelain").stdout, "")
        self.commit(self.other, "actualizacion.txt")
        self.assertIn("actualizada", self.run_hook("UserPromptSubmit"))
        self.assertEqual(workspace(self.local).root, destination.resolve())
        self.assertEqual(digest(original), proof)
        self.assertTrue(current_approval(migrated))
        self.assertEqual((migrated / "descargo.docx").read_bytes(), b"edicion local")
        self.assertTrue((updated / "acta.pdf").is_file())
        self.assertEqual(self.git(self.local, "status", "--porcelain").stdout, "")

    @unittest.skipUnless(os.name == "posix" and os.geteuid() != 0, "Se requieren permisos POSIX no privilegiados")
    def test_sin_permiso_de_bloqueo_no_indica_otra_sesion(self):
        state = self.local / ".git/sincronizacion"
        state.mkdir()
        state.chmod(0o500)
        self.addCleanup(state.chmod, 0o700)
        self.commit(self.other, "nueva-version.txt")
        message = self.run_hook("UserPromptSubmit")
        self.assertIn("permisos", message)
        self.assertNotIn("sincronización activa", message)
        self.assertFalse((self.local / "nueva-version.txt").exists())
        self.assertFalse((state / "lock").exists())

    def test_unknown_owner_blocks_update_and_diagnosis_preserves_state(self):
        lock = self.local / ".git/sincronizacion/lock"
        lock.mkdir(parents=True)
        self.commit(self.other, "nuevo.txt")
        self.assertIn("indeterminado", self.run_hook("UserPromptSubmit"))
        self.assertFalse((self.local / "nuevo.txt").exists())
        report = run_bash(f'bash "{HOOKS_DIRECTORY.as_posix()}/sincronizar-remoto.sh" --diagnostico',
                          extra_environment={"CLAUDE_PROJECT_DIR": str(self.local)})
        self.assertIn("indeterminado", report.stderr)
        self.assertEqual(list(lock.iterdir()), [])

    def test_live_lock_then_abandoned_lock(self):
        self.commit(self.other, "nuevo.txt")
        script = HOOKS_DIRECTORY.as_posix() + "/bloqueo.sh"
        with subprocess.Popen([BASH, "-c", f'source "{script}"; state_directory=.git/sincronizacion; '
                               'mkdir -p "$state_directory"; acquire_lock && echo listo && read -r done'],
                              cwd=self.local, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as owner:
            try:
                self.assertEqual(owner.stdout.readline().strip(), "listo")
                self.assertIn("activa", self.run_hook("UserPromptSubmit"))
                self.assertFalse((self.local / "nuevo.txt").exists())
            finally:
                owner.kill()
                owner.wait()
        self.assertIn("actualizada", self.run_hook("UserPromptSubmit"))
        self.assertFalse((self.local / ".git/sincronizacion/lock").exists())

    def test_session_start_fetches_and_rebases_new_commits(self):
        self.commit(self.other, "nuevo.txt")
        self.assertIn("actualizada", self.run_hook("SessionStart"))
        self.assertTrue((self.local / "nuevo.txt").is_file())

    def test_session_start_is_silent_when_up_to_date(self):
        self.assertEqual("", self.run_hook("SessionStart"))

    def test_independent_edits_survive_update(self):
        self.commit(self.other, "nuevo.txt")
        (self.local / "base.txt").write_text("cambio local", encoding="utf-8")
        self.assertIn("actualizada", self.run_hook("SessionStart"))
        self.assertTrue((self.local / "nuevo.txt").exists())
        self.assertEqual((self.local / "base.txt").read_text(encoding="utf-8"), "cambio local")

    def test_prompt_is_silent_when_nothing_was_fetched(self):
        self.assertEqual(self.run_hook("UserPromptSubmit"), "")

    def test_prompt_integrates_without_waiting_for_another_message(self):
        self.commit(self.other, "nuevo.txt")
        self.assertIn("actualizada", self.run_hook("UserPromptSubmit"))
        self.assertTrue((self.local / "nuevo.txt").is_file())

    def test_local_edits_and_untracked_files_block_overwrite(self):
        for name in ("nuevo.txt", "base.txt", "ignorado.txt"):
            with self.subTest(name=name):
                if name == "ignorado.txt":
                    (self.local / ".git/info/exclude").write_text(name, encoding="utf-8")
                (self.local / name).write_text("local", encoding="utf-8")
                (self.other / name).write_text("remoto", encoding="utf-8")
                self.git(self.other, "add", name)
                self.git(self.other, "commit", "-m", "edición")
                self.git(self.other, "push")
                self.assertIn("pendiente", self.run_hook("UserPromptSubmit"))
                self.assertEqual((self.local / name).read_text(), "local")
                if name == "base.txt":
                    self.git(self.local, "restore", name)
                else:
                    (self.local / name).unlink()
                self.assertIn("actualizada", self.run_hook("UserPromptSubmit"))

    def test_reports_version_and_categories_only_once(self):
        (self.other / "juzgados").mkdir()
        self.commit(self.other, "juzgados/privado.txt")
        message = self.run_hook("SessionStart")
        self.assertIn(self.git(self.local, "rev-parse", "--short", "HEAD").stdout.strip(), message)
        self.assertIn("expedientes", message)
        self.assertNotIn("privado", message)
        self.assertEqual("", self.run_hook("UserPromptSubmit"))
        result = run_bash(f'bash "{(HOOKS_DIRECTORY / "sincronizar-remoto.sh").as_posix()}" --diagnostico',
                          extra_environment={"CLAUDE_PROJECT_DIR": str(self.local)})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("pendientes 0", result.stdout)
        self.assertNotIn("sin registro", result.stdout)

    def test_release_notes_and_version_come_from_incoming_commit(self):
        (self.other / ".agents").mkdir()
        (self.other / ".agents/novedades.md").write_text(
            "# 1.2.3\n\n- Se mejoró el cálculo.\n\n# 1.2.2\n- Anterior.\n", encoding="utf-8")
        self.git(self.other, "add", ".agents/novedades.md")
        self.git(self.other, "commit", "-m", "novedades")
        self.git(self.other, "push")
        message = self.run_hook("UserPromptSubmit")
        self.assertIn("1.2.3", message)
        self.assertIn("Se mejoró el cálculo.", message)
        self.assertNotIn("Anterior", message)

    def test_network_failure_is_visible_then_recovers(self):
        self.commit(self.other, "nuevo.txt")
        remote = self.directory / "remoto.git"
        offline = remote.rename(self.directory / "sin-red")
        message = self.run_hook("UserPromptSubmit")
        self.assertIn("2 intentos", message)
        self.assertNotIn(str(self.directory), message)
        self.assertFalse((self.local / "nuevo.txt").exists())
        offline.rename(remote)
        self.assertIn("actualizada", self.run_hook("UserPromptSubmit"))

    def test_staged_changes_keep_their_index_and_working_copy(self):
        self.commit(self.other, "nuevo.txt")
        (self.local / "base.txt").write_text("preparado", encoding="utf-8")
        self.git(self.local, "add", "base.txt")
        (self.local / "base.txt").write_text("pendiente", encoding="utf-8")
        self.assertIn("actualizada", self.run_hook("UserPromptSubmit"))
        self.assertEqual(self.git(self.local, "show", ":base.txt").stdout, "preparado")
        self.assertEqual((self.local / "base.txt").read_text(), "pendiente")

    def test_missing_upstream_is_reported(self):
        self.git(self.local, "branch", "--unset-upstream")
        self.assertIn("seguimiento", self.run_hook("UserPromptSubmit"))

    def test_in_progress_operation_blocks_update(self):
        self.commit(self.other, "nuevo.txt")
        (self.local / ".git/rebase-merge").mkdir()
        self.assertIn("en curso", self.run_hook("SessionStart"))
        self.assertFalse((self.local / "nuevo.txt").exists())

    def test_rebase_allows_tracked_file_replaced_by_directory(self):
        (self.other / "base.txt").unlink()
        (self.other / "base.txt").mkdir()
        self.commit(self.other, "base.txt/hijo")
        (self.local / "local.txt").write_text("local", encoding="utf-8")
        self.git(self.local, "add", "local.txt")
        self.git(self.local, "commit", "-m", "local")
        self.assertIn("actualizada", self.run_hook("UserPromptSubmit"))
        self.assertTrue((self.local / "base.txt/hijo").is_file())
        self.assertEqual((self.local / "local.txt").read_text(), "local")

    def test_rebase_preserves_ignored_parent_file(self):
        (self.other / "carpeta").mkdir()
        self.commit(self.other, "carpeta/hijo")
        (self.local / ".git/info/exclude").write_text("carpeta", encoding="utf-8")
        (self.local / "carpeta").write_text("local", encoding="utf-8")
        self.git(self.local, "commit", "--allow-empty", "-m", "local")
        self.assertIn("pendiente", self.run_hook("UserPromptSubmit"))
        self.assertEqual((self.local / "carpeta").read_text(), "local")

    def test_rebase_preserves_ignored_files(self):
        self.commit(self.other, "ignorado.txt")
        (self.local / ".git/info/exclude").write_text("ignorado.txt", encoding="utf-8")
        (self.local / "ignorado.txt").write_text("local", encoding="utf-8")
        self.git(self.local, "commit", "--allow-empty", "-m", "local")
        self.run_hook("SessionStart")
        self.assertEqual((self.local / "ignorado.txt").read_text(), "local")

    def test_conflicting_rebase_is_aborted(self):
        self.commit(self.other, "conflicto.txt")
        (self.local / "conflicto.txt").write_text("versión local", encoding="utf-8")
        self.git(self.local, "add", "conflicto.txt")
        self.git(self.local, "commit", "--quiet", "-m", "local")
        self.assertIn("se abortó el rebase", self.run_hook("SessionStart"))
        self.assertEqual((self.local / "conflicto.txt").read_text(encoding="utf-8"), "versión local")
        self.assertFalse((self.local / ".git" / "rebase-merge").exists())


if __name__ == "__main__":
    unittest.main()
