"""Offline checks for the distributed files; no network or model needed."""
import re
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

SKILL = Path(__file__).resolve().parents[1] / "skills" / "cityu-macau-campus-assistant"
REFS = SKILL / "references"


def reference(name):
    return (REFS / (name + ".md")).read_text(encoding="utf-8")


def section(name, heading):
    """Limit checks to one heading and its children, including the applicable cohort."""
    text = reference(name)
    level = len(heading.split()[0])
    marker = "\n" + heading + "\n"
    if text.count(marker) != 1:
        raise AssertionError(f"Missing or ambiguous heading in {name}: {heading}")
    return re.split(r"(?m)^#{1,%d} " % level, text.split(marker)[1], maxsplit=1)[0]


class KnowledgeTests(unittest.TestCase):
    def test_references_have_provenance_and_working_local_links(self):
        docs = sorted(REFS.rglob("*.md"))
        self.assertTrue(docs)
        entry = SKILL / "SKILL.md"
        listed = []
        contents = {path: path.read_text(encoding="utf-8") for path in [entry, *docs]}
        for path, text in contents.items():
            with self.subTest(file=path.name):
                if path in docs:
                    self.assertRegex(text, r"20\d\d[-年/]")
                    self.assertRegex(text, r"https?://[^\s)]+")
                for target in re.findall(r"\]\(([^\s)]+)\)", text):
                    url = urlsplit(target)
                    if not url.scheme:
                        local = (path.parent / unquote(url.path)).resolve() if url.path else path
                        self.assertIn(SKILL, local.parents, target)
                        self.assertTrue(local.is_file(), (path, target))
                        if path == entry:
                            listed.append(local)
                        if url.fragment:
                            anchor = f'<a id="{unquote(url.fragment)}"></a>'
                            self.assertEqual(contents[local].count(anchor), 1, target)
        self.assertCountEqual(listed, docs)

    def test_fees_by_cohort_program_and_currency(self):
        mainland = section("admissions", "#### 2027/2028 内地硕博课程与每学年学费")
        self.assertIn("https://ado.cityu.edu.mo/list-26/257", mainland)
        self.assertIn("| 学院/研究院 | 课程 | 学费/学年 |", mainland)
        local = section("admissions", "#### 2027/2028 硕士课程学费（每学年）")
        self.assertIn("https://ado.cityu.edu.mo/list-6/260", local)
        self.assertIn("| 课程 | 澳门本地（MOP） | 香港、台湾及其他地区（HKD） |", local)
        for table, program, row in [
            (mainland, "人工智能硕士", "| 数据科学学院 | 人工智能硕士 | HKD 125,000/学年 |"),
            (mainland, "艺术学硕士", "| 创新设计学院 | 艺术学硕士（中文学制） | HKD 125,000/学年 |"),
            (local, "人工智能硕士", "| 人工智能硕士（MAI） | 42,000 | 125,000 |"),
            (local, "艺术学硕士", "| 艺术学硕士（中文学制） | 42,000 | 125,000 |"),
        ]:
            self.assertEqual([line for line in table.splitlines()
                              if line.startswith("|") and program in line], [row])
        self.assertNotIn("美术硕士", local)
        fds = section("fds", "### 3.2 2027/2028 内地硕博招生与学费")
        self.assertIn("admissions.md#mainland-grad-2027", fds)
        self.assertNotRegex(fds, r"\d{2,3},\d{3}", "Maintain the fee only in admissions.md")

    def test_historical_grades(self):
        grade = section("student_services", "### 12.4.1 成绩等级与 GPA（平均绩点）计算方法")
        for fact in ["2024 年版", "2024本科生手冊.pdf", "2024研究生手冊.pdf", "不能将此表直接当作 2026",
                     "Σ（科目学分 × 科目绩点）÷ Σ（计入的科目学分）", "3.60"]:
            self.assertIn(fact, unquote(grade))
        rows = [line.strip("|").split("|") for line in grade.splitlines() if line.startswith("|")]
        self.assertEqual(len({len(row) for row in rows}), 1)
        grades = {letter.strip(): points.strip() for letter, points in zip(rows[0], rows[-1])}
        self.assertEqual((grades["A"], grades["B"], grades["D"]), ("4.0", "3.0", "1.0"))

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
            ("campus_map", None, ["| B1 | 第一座 |", "https://www.cityu.edu.mo/wp-content/uploads/img/map.png"]),
            ("arrival", "## 8. 新生入学与注册流程", ["2026/2027", "2627新生註冊時間表.pdf"]),
            ("arrival", "### 10.2 2026 级内地研究生住宿申请（本轮已截止）",
             ["2026 级内地硕士、博士新生", "7 月 21 日 23:59", "https://ado.cityu.edu.mo/notice/224"]),
            ("arrival", "### 10.4 大一新生住宿规则提示", ["澳门/珠海", "适用范围差异", "书面确认"]),
            ("fds", "### 9.2 MDS 学分结构", ["本人入学年度", "| **总计** | 课程 + 学术活动 + 论文 | **37** |",
                                          "https://fds.cityu.edu.mo/MastersProgramme"]),
            ("fds", "### 10.2 MCS 学分结构", ["本人入学年度", "| **总计** | 课程 + 学术活动 + 论文 | **37** |",
                                           "https://fds.cityu.edu.mo/page-136"]),
            ("iusd", "### 2.5 2025 级学术活动与成果要求",
             ["2025 级 MUD", "在学期间至少 5 次", "每年 5 次", "1756266394316131.pdf"]),
            ("iusd", "### 3.8 2026 级 DUD 学术活动、考试与论文要求",
             ["投稿前取得导师同意", "第一或第二署名单位", "1788326413764020.pdf"]),
            ("fitm", "### 4.5.8 实习资讯与年度边界",
             ["2026–2027", "至少 **4 个月且累计 800 小时**", "https://fitm.cityu.edu.mo/uploads/"]),
            ("student_services", "### 12.2 网上选课（选科）与课表",
             ["选科系统", "先修科目", "TronClass", "2024/2025", "24-25-1st-SEM-", "不能据此确定本学期"]),
            ("campus_culture", None, ["维护者", "2026-10-05", "2020-10-09", "历史活动"]),
        ]
        for file, heading, facts in cases:
            with self.subTest(file=file, first=facts[0]):
                text = section(file, heading) if heading else reference(file)
                for fact in facts:
                    self.assertIn(fact, text, f"Missing {fact!r} in {file}")


if __name__ == "__main__":
    unittest.main()
