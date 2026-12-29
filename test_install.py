"""Exercise the installer from an unrelated project, without network access."""

import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
SKILL = "deeptech-first-principles"


class InstallTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name) / "new project"
        self.project.mkdir()

    def run_install(self, destination):
        return subprocess.run(
            [sys.executable, "-I", ROOT / "install.py", destination],
            cwd=self.project, capture_output=True, text=True, encoding="utf-8",
        )

    def test_chat_guide_includes_first_principles(self):
        guide = (ROOT / "SECOND-READ.txt").read_text(encoding="utf-8")
        source = (ROOT / "skills" / SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(source.split("---\n", 2)[2].strip(), guide)

    def test_project_install_and_rerun(self):
        for folder in (".agents/skills", ".claude/skills"):
            with self.subTest(folder=folder):
                result = self.run_install(folder)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("3/3 files passed", result.stdout)
                self.assertIn("Range 40", result.stdout)
                self.assertIn("deep-tech-answer.json | contradicted", result.stdout)
                self.assertIn("Potential defensibility | 3/10", result.stdout)
                self.assertIn("round-answer.json", result.stdout)
                dest = self.project / folder
                skill = dest / SKILL
                self.assertEqual(list(dest.rglob("SKILL.md")), [skill / "SKILL.md"])
                source = ROOT / "skills" / SKILL
                for name in ("SKILL.md", "agents/openai.yaml", "scripts/review.py"):
                    self.assertEqual((skill / name).read_bytes(), (source / name).read_bytes())
                for guide in (source / "references").glob("*.md"):
                    self.assertEqual((skill / "references" / guide.name).read_bytes(), guide.read_bytes())
                self.assertEqual((skill / "LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes())
                for example in ("case", "deep-tech", "pre-seed", "round"):
                    case = f"examples/{example}.json"
                    prompt = subprocess.check_output(
                        [sys.executable, "-I", "scripts/review.py", case], cwd=skill)
                    self.assertEqual(prompt, subprocess.check_output(
                        [sys.executable, "-I", "review.py", case], cwd=ROOT))
                again = self.run_install(folder)
                self.assertEqual(again.returncode, 0, again.stderr)
                self.assertIn("0 new files", again.stdout)

    def test_conflict_stops_before_any_copy(self):
        dest = self.project / ".agents" / "skills"
        existing = dest / SKILL / "examples" / "round-answer.json"
        existing.parent.mkdir(parents=True)
        existing.write_text("my local skill", encoding="utf-8")
        result = self.run_install(dest)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Different file", result.stderr)
        self.assertEqual(existing.read_text(encoding="utf-8"), "my local skill")
        self.assertEqual([p for p in dest.rglob("*") if p.is_file()], [existing])

    def test_active_second_read_stops_before_any_copy(self):
        dest = self.project / ".agents" / "skills"
        original = dest / "second-read" / "SKILL.md"
        original.parent.mkdir(parents=True)
        data = b"my old review skill"
        original.write_bytes(data)
        result = self.run_install(dest)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("outside", result.stderr)
        self.assertEqual(original.read_bytes(), data)
        self.assertEqual(list(dest.iterdir()), [original.parent])

    def test_blocked_directory_does_not_leave_a_partial_install(self):
        dest = self.project / ".agents" / "skills"
        dest.mkdir(parents=True)
        blocked = dest / SKILL
        blocked.write_text("unrelated", encoding="utf-8")
        result = self.run_install(dest)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(list(dest.iterdir()), [blocked])
