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
        result = run_bash(f'bash "{script}" {event}', stdin="{}", extra_environment={"CLAUDE_PROJECT_DIR": str(self.local)})
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["systemMessage"] if result.stdout.strip() else ""

    def test_session_start_fetches_and_rebases_new_commits(self):
        self.commit(self.other, "nuevo.txt")
        self.assertIn("actualizada", self.run_hook("SessionStart"))
        self.assertTrue((self.local / "nuevo.txt").is_file())

    def test_session_start_reports_when_up_to_date(self):
        self.assertIn("al día", self.run_hook("SessionStart"))

    def test_uncommitted_changes_are_never_touched(self):
        self.commit(self.other, "nuevo.txt")
        (self.local / "base.txt").write_text("cambio local", encoding="utf-8")
        self.assertIn("sin commitear", self.run_hook("SessionStart"))
        self.assertFalse((self.local / "nuevo.txt").exists())
        self.assertEqual((self.local / "base.txt").read_text(encoding="utf-8"), "cambio local")

    def test_prompt_is_silent_when_nothing_was_fetched(self):
        self.assertEqual(self.run_hook("UserPromptSubmit"), "")

    def test_prompt_integrates_commits_from_a_previous_fetch(self):
        self.commit(self.other, "nuevo.txt")
        self.git(self.local, "fetch", "--quiet")  # Lo que dejó el fetch en segundo plano del mensaje anterior.
        self.assertIn("actualizada", self.run_hook("UserPromptSubmit"))
        self.assertTrue((self.local / "nuevo.txt").is_file())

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
