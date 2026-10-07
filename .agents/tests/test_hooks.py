"""Tests de los hooks compartidos por Claude Code y Codex, ejecutados con bash real."""
import json
import os
import shutil
import subprocess
import unittest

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


if __name__ == "__main__":
    unittest.main()
