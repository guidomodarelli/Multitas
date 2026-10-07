"""Tests de la sincronización de stubs de skills para Claude Code (.claude/skills/ desde .agents/skills/)."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from soporte import load_script

sincronizar_skills = load_script(".agents/scripts/sincronizar_skills.py", "sincronizar_skills")

FRONTMATTER = "name: prueba\ndescription: Skill de prueba."


class SyncSkillsTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.source = root / ".agents" / "skills"
        self.discovery = root / ".claude" / "skills"
        for name, value in (("PROJECT_ROOT", root), ("SOURCE_SKILLS_DIRECTORY", self.source), ("DISCOVERY_SKILLS_DIRECTORY", self.discovery)):
            self.addCleanup(setattr, sincronizar_skills, name, getattr(sincronizar_skills, name))
            setattr(sincronizar_skills, name, value)

    def add_skill(self, name, content=f"---\n{FRONTMATTER}\n---\n\n# Prueba\n"):
        (self.source / name).mkdir(parents=True)
        (self.source / name / "SKILL.md").write_text(content, encoding="utf-8")

    def run_main(self, *arguments):
        with contextlib.redirect_stdout(io.StringIO()):
            return sincronizar_skills.main(list(arguments))

    def stub(self, name):
        return (self.discovery / name / "SKILL.md").read_text(encoding="utf-8")

    def test_creates_stub_with_same_frontmatter_pointing_to_the_skill(self):
        self.add_skill("prueba")
        self.assertEqual(self.run_main(), 0)
        stub = self.stub("prueba")
        self.assertTrue(stub.startswith(f"---\n{FRONTMATTER}\n---\n"))
        self.assertIn(".agents/skills/prueba/SKILL.md", stub)

    def test_verify_reports_differences_without_writing(self):
        self.add_skill("prueba")
        self.assertEqual(self.run_main("--verificar"), 1)
        self.assertFalse((self.discovery / "prueba").exists())
        self.run_main()
        self.assertEqual(self.run_main("--verificar"), 0)

    def test_frontmatter_change_updates_stub(self):
        self.add_skill("prueba")
        self.run_main()
        (self.source / "prueba" / "SKILL.md").write_text("---\nname: prueba\ndescription: Nueva.\n---\n", encoding="utf-8")
        self.assertEqual(self.run_main("--verificar"), 1)
        self.run_main()
        self.assertIn("description: Nueva.", self.stub("prueba"))

    def test_orphan_generated_stubs_are_removed_but_manual_skills_are_kept(self):
        self.add_skill("prueba")
        self.add_skill("vieja")
        self.run_main()
        manual = self.discovery / "manual"
        manual.mkdir()
        (manual / "SKILL.md").write_text("---\nname: manual\n---\n", encoding="utf-8")
        for path in (self.source / "vieja").iterdir():
            path.unlink()
        (self.source / "vieja").rmdir()
        self.run_main()
        self.assertFalse((self.discovery / "vieja").exists())
        self.assertTrue(manual.exists())

    def test_skill_without_frontmatter_fails_with_clear_message(self):
        self.add_skill("prueba", "# Sin frontmatter\n")
        with self.assertRaises(SystemExit) as raised:
            self.run_main()
        self.assertIn("no empieza con un frontmatter", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
