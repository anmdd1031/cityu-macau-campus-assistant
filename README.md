# 澳城大校园资讯

这是一个自带本地知识库的澳门城市大学校园问答 Skill。学生可以查询招生、注册、学费、住宿、校园服务、课程与毕业规定，以及教师公开研究方向。资料注明适用学年、来源和核验范围。录取、宿位、导师名额及毕业资格由学校或主管部门确认。

开发者为金添、李俞萱、金泽同、汪家怡。指导老师为蔡剑平。研发单位为澳门城市大学数据科学学院。

## 安装与使用

将整个 [cityu-macau-campus-assistant](skills/cityu-macau-campus-assistant/) 文件夹复制到宿主的 Skill 目录，保留 `SKILL.md` 与 `references/` 的相对位置。Codex 本地用户可放在 `$CODEX_HOME/skills/`（默认 `~/.codex/skills/`），在新会话里选择或用 `$cityu-macau-campus-assistant` 调用。更新已有安装时，用完整的新目录替换原安装副本，避免残留旧版资料。

例如可以问：“2027/2028 内地生读人工智能硕士，每学年多少港元？请给我当届简章。”也可以问：“读城市规划与设计博士，2025 级和 2026 级的发表要求有什么区别？”

宿主只需能读取 UTF-8 Markdown。可从 [SKILL.md 的资料目录](skills/cityu-macau-campus-assistant/SKILL.md)直接打开各主题、学院或师资文件。支持全文检索时，可按问题搜索正文，结合小节标题、表头和出处阅读。无法访问本地附件的平台需先导入相应资料。联网可补查最新官网，离线回答注明本地版本。问答安装无需 Python、数据库、服务或 API 密钥。其他平台的自动发现、附件容量与联网能力取决于宿主，需在相应平台验证。

## 目录

```text
skills/cityu-macau-campus-assistant/
  SKILL.md                使用范围、检索与引用原则
  references/             全校事务、学院与研究院资料
    faculty/              学院师资名册与 FDS 科研证据
maintenance/
  prepare_update.py       从人工核对过的资料生成更新补丁
  audit/                  官网批量抓取、附件审计、OCR 及相应测试
tests/                    知识完整性、问答回归与更新验证
docs/                     更新日志、历史审计与基准证据
```

## 手动更新知识

在仓库根目录操作。按具体问题打开发布部门的中文通知或附件，核对适用人群、学院、学年、版本和例外。将需更新的**完整文件**复制到单独的草稿目录（例如 `.cache/drafts/`），按 `references/` 的相对路径摆放；新增主题可直接创建 Markdown。保留仍适用的旧届规定，把来源和核验日期写在相关表格或段落旁。教师变动要同时核对名册与该教师的科研资料。更新日期使用北京时间，定向更新只标记实际核对的条目。

同一学年、生源、专业和学制的招生处学费只在 `admissions.md` 对应表格维护，学院资料链接到相应章节。保留独立的学院简章、不同届次及例外。科研原文按项目和论文换行，保留姓名、原文顺序、完整网址和教师锚点。历史抓取统计放在维护记录中，知识条目保留核验日期与适用范围。招生季核对日期、费用和奖助。按学期复查师资、导师资格、实习及表格，按入学年复查培养方案、学分、发表与答辩细则。

用 Python 3 和 Git 预览变更。生成命令只比较草稿里的文件，现有补丁文件另取新名。

```sh
python maintenance/prepare_update.py .cache/drafts .cache/campus-update.patch
git apply --stat .cache/campus-update.patch
git apply --check .cache/campus-update.patch
```

打开补丁核对增删行和来源后，应用补丁。运行期间如有人修改了同一段，Git 会报告冲突，重新核对后生成新补丁。修订完成后，把本次实际变动记入[更新日志](docs/changelog.md)。

```sh
git apply .cache/campus-update.patch
```

新增或改名时，另行同步修改 `SKILL.md` 的目录和相关引用，确保每份资料有一个直接入口。然后运行离线测试，按[问答回归题](tests/questions.md)复查改动涉及的答案。

```sh
python -B -X utf8 -m unittest discover -s tests -v
```

## 可选的全站核验

仅在维护者需要系统复核官网时运行。爬虫与审计复用 `.cache/cityu-official-crawl/` 的状态、锁和附件。按顺序一次运行一个命令，爬虫默认串行，启动请求间隔至少 1 秒，遵守 robots、403 和 429 处理规则。抓取结果写入缓存；查到的新内容仍须核对适用范围并通过上面的补丁流程纳入知识库。

```sh
python maintenance/audit/crawl_official_sites.py --help
python maintenance/audit/crawl_official_sites.py
python maintenance/audit/crawl_official_sites.py --report-only --verify-complete
```

检查 PDF 与 Office 附件时，可在独立的 Python 3.12 环境安装 `maintenance/audit/requirements-audit.txt`。需 OCR 时再安装同目录的 `requirements-ocr.txt`。保留访问失败、附件待目视核对、未解决来源等记录。页面可访问或已提取文字，只能证明对应步骤完成。

```sh
python maintenance/audit/ocr_official_documents.py --help
python maintenance/audit/audit_official_crawl.py --verify-complete
python -B -X utf8 -m unittest discover -s maintenance/audit -q
```

依赖旧版 `runtime/host.py`、`query.py` 或 `read_sections.py` 的应用需保留其已验证的旧版副本，迁移到文件读取后再更新。贡献流程见[贡献指南](CONTRIBUTING.md)。
