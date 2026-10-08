"""Tests del verificador de paridad entre Claude Code y Codex."""
import json
import tempfile
import unittest
from pathlib import Path

from soporte import load_script

verificar_paridad = load_script(".agents/scripts/verificar_paridad.py", "verificar_paridad")

SCRIPT = "sincronizar-remoto.sh"


def hooks_file(directory, name, handler):
    path = Path(directory) / name
    path.write_text(json.dumps({"hooks": {"SessionStart": [{"matcher": "startup|clear", "hooks": [handler]}]}}), encoding="utf-8")
    return path


class HookParityTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.original_root = verificar_paridad.PROJECT_ROOT
        verificar_paridad.PROJECT_ROOT = Path(self.directory.name)

    def tearDown(self):
        verificar_paridad.PROJECT_ROOT = self.original_root
        self.directory.cleanup()

    def test_scripts_are_read_from_command_and_command_windows(self):
        path = hooks_file(self.directory.name, "codex.json", {
            "command": f'bash "$(git rev-parse --show-toplevel)/.agents/hooks/{SCRIPT}"',
            "commandWindows": f"powershell -Command \"& (Join-Path (git rev-parse --show-toplevel) '.agents/hooks/ejecutar-hook.ps1') {SCRIPT}\"",
        })
        problems = []
        scripts = verificar_paridad.hook_scripts_by_event(path, "Codex", problems)
        self.assertEqual(scripts, {("SessionStart", "startup|clear"): {SCRIPT}})
        self.assertEqual(problems, [])

    def test_codex_sh_hook_without_command_windows_is_reported(self):
        path = hooks_file(self.directory.name, "codex.json", {"command": f"bash .agents/hooks/{SCRIPT}"})
        problems = []
        verificar_paridad.hook_scripts_by_event(path, "Codex", problems)
        self.assertTrue(any("commandWindows" in problem for problem in problems))

    def test_invalid_json_is_reported(self):
        path = Path(self.directory.name) / "roto.json"
        path.write_text("{", encoding="utf-8")
        problems = []
        self.assertEqual(verificar_paridad.hook_scripts_by_event(path, "Claude Code", problems), {})
        self.assertTrue(any("no es JSON válido" in problem for problem in problems))


class CodexConfigTest(unittest.TestCase):
    def check(self, content):
        original = verificar_paridad.CODEX_CONFIG
        with tempfile.TemporaryDirectory() as directory:
            verificar_paridad.CODEX_CONFIG = Path(directory) / "config.toml"
            verificar_paridad.PROJECT_ROOT, original_root = Path(directory), verificar_paridad.PROJECT_ROOT
            try:
                verificar_paridad.CODEX_CONFIG.write_text(content, encoding="utf-8")
                return verificar_paridad.check_codex_config()
            finally:
                verificar_paridad.CODEX_CONFIG, verificar_paridad.PROJECT_ROOT = original, original_root

    def test_hooks_enabled_and_question_tool_disabled_passes(self):
        self.assertEqual(self.check("[features]\nhooks = true\ndefault_mode_request_user_input = false\n"), [])

    def test_disabled_hooks_are_reported(self):
        problems = self.check("[features]\nhooks = false\n")
        self.assertEqual(len(problems), 1)
        self.assertIn("hooks = true", problems[0])

    def test_enabled_question_tool_is_reported(self):
        # request_user_input se omite sola tras un timeout: en Codex las preguntas se hacen en texto.
        problems = self.check("[features]\nhooks = true\ndefault_mode_request_user_input = true\n")
        self.assertEqual(len(problems), 1)
        self.assertIn("no debe habilitar default_mode_request_user_input", problems[0])


if __name__ == "__main__":
    unittest.main()
