import subprocess
import tempfile
import unittest
from pathlib import Path

from maintenance.prepare_update import REFERENCES, prepare_patch


class UpdateTests(unittest.TestCase):
    def test_preview_apply_new_topic_and_reject_stale_batch(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp) / "repo"
            live = repo / REFERENCES
            live.mkdir(parents=True)
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            drafts = Path(temp) / "drafts"
            drafts.mkdir()
            name = "住宿 申请.md"
            (live / name).write_bytes("旧学年\n已核实\n".encode())
            (drafts / name).write_text("旧学年\n已核实\n新学年\n", encoding="utf-8")
            (drafts / "新主题.md").write_text("公开来源", encoding="utf-8")
            patch = prepare_patch(repo, drafts).encode()
            self.assertEqual((live / name).read_text(encoding="utf-8"), "旧学年\n已核实\n")
            def apply(*flags):
                return subprocess.run(["git", "apply", *flags, "-"], cwd=repo, input=patch, capture_output=True)

            self.assertEqual(apply("--check").returncode, 0)
            # A changed source must prevent the whole patch, including the new topic.
            (live / name).write_bytes("同时维护的资料\n".encode())
            self.assertNotEqual(apply().returncode, 0)
            self.assertFalse((live / "新主题.md").exists())
            (live / name).write_bytes("旧学年\n已核实\n".encode())
            result = apply()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(prepare_patch(repo, drafts), "")
            self.assertEqual((live / "新主题.md").read_text(encoding="utf-8"), "公开来源")

    def test_empty_or_overlapping_draft_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            live = root / REFERENCES
            live.mkdir(parents=True)
            with self.assertRaisesRegex(ValueError, "separate draft"):
                prepare_patch(root, live)
            drafts = root / "drafts"
            drafts.mkdir()
            with self.assertRaisesRegex(ValueError, "No Markdown"):
                prepare_patch(root, drafts)
            (drafts / "topic.md").touch()
            with self.assertRaisesRegex(ValueError, "Empty draft"):
                prepare_patch(root, drafts)

