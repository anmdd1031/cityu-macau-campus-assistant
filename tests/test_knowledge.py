"""Offline checks for the distributed files; no network or model needed."""
import re
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

SKILL = Path(__file__).resolve().parents[1] / "skills" / "cityu-macau-campus-assistant"
REFS = SKILL / "references"


def reference(name):
    return (REFS / (name + ".md")).read_text(encoding="utf-8")


class KnowledgeTests(unittest.TestCase):
    def test_references_have_provenance_and_working_local_links(self):
        docs = sorted(REFS.rglob("*.md"))
        self.assertTrue(docs)
        for path in [SKILL / "SKILL.md", *docs]:
            text = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                if path in docs:
                    self.assertRegex(text, r"20\d\d[-年/]")
                    self.assertRegex(text, r"https?://[^\s)]+")
                for target in re.findall(r"\]\(([^\s)]+)\)", text):
                    url = urlsplit(target)
                    if not url.scheme and url.path:
                        local = (path.parent / unquote(url.path)).resolve()
                        self.assertIn(SKILL, local.parents, target)
                        self.assertTrue(local.is_file(), (path, target))

    def test_faculty_identity_matches_linked_evidence(self):
        evidence = reference("faculty/fds_official_evidence")
        roster = reference("faculty/fds_mentors")
        rows = re.findall(r"^\| (\d+) \| ([^|]+?) \| (.+)$", roster, re.M)
        headings = re.findall(r'<a id="teacher-(\d+)"></a>\s+## \d+\. ([^\n]+)', evidence)
        self.assertTrue(rows)
        self.assertEqual(len({n for n, _, _ in rows}), len(rows))
        self.assertEqual(sorted((n, name) for n, name, _ in rows), sorted(headings))
        for n, name, row in rows:
            self.assertIn(f"fds_official_evidence.md#teacher-{n})", row, name)
        sui = next(row for _, name, row in rows if name.startswith("眭相傑（"))
        self.assertIn("xjsui@cityu.edu.mo", sui)
        self.assertIn("https://fds.cityu.edu.mo/members/390)", sui)

    def test_visual_research_directions_and_tag_only_evidence(self):
        # Regression for the dated roster. Review the fixture when the roster changes.
        roster = reference("faculty/fds_mentors")
        direct, tags = set(), set()
        vision = re.compile("视觉|視覺|图像|圖像|computer vision|image", re.I)
        for row in roster.splitlines():
            if not re.match(r"^\| \d+ \|", row):
                continue
            _, name, _, qualification, _, direction, labels, *_ = row.strip("|").split("|")
            if "硕士生导师" in qualification:
                name = name.split("（")[0].strip().strip("\u200b")
                if vision.search(direction):
                    direct.add(name)
                elif vision.search(labels):
                    tags.add(name)
        self.assertEqual(direct, set("辜嘉 孫鑫 丁聖勇 李悦翔 張琪 眭相傑 劉銀龍 周大為".split()))
        self.assertEqual(tags, {"崔三帥", "劉馳", "朱泓光"})

    def test_known_answers_and_their_sources(self):
        cases = [
            ("campus_map", ["| B1 | 第一座 |", "https://www.cityu.edu.mo/wp-content/uploads/img/map.png"]),
            ("fds", ["2027/2028 内地", "人工智能硕士", "HKD 125,000/学年", "https://ado.cityu.edu.mo/list-26/257"]),
            ("arrival", ["2026 级内地硕士、博士新生", "7 月 21 日 23:59", "https://ado.cityu.edu.mo/notice/224", "2627新生註冊時間表.pdf"]),
            ("arrival", ["澳门/珠海", "适用范围差异", "书面确认"]),
            ("fds", ["本人入学年度", "37", "https://fds.cityu.edu.mo/MastersProgramme", "https://fds.cityu.edu.mo/page-136"]),
            ("iusd", ["2025 级 MUD", "在学期间至少 5 次", "每年 5 次", "2026 级 DUD", "投稿前取得导师同意", "第一或第二署名单位", "1788326413764020.pdf"]),
            ("fitm", ["2026–2027", "800 小时", "https://fitm.cityu.edu.mo/uploads/"]),
            ("campus_culture", ["维护者", "2026-10-05", "2020-10-09", "历史活动"]),
        ]
        for file, facts in cases:
            with self.subTest(file=file, first=facts[0]):
                text = reference(file)
                for fact in facts:
                    self.assertIn(fact, text, f"Missing {fact!r} in {file}")


if __name__ == "__main__":
    unittest.main()
