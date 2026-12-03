"""Generate a reviewable Git patch from curated UTF-8 reference files."""
import argparse
import difflib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCES = Path("skills/cityu-macau-campus-assistant/references")


def prepare_patch(repository: Path, drafts: Path) -> str:
    references = (repository / REFERENCES).resolve()
    drafts = drafts.resolve(strict=True)
    if not drafts.is_dir() or drafts == references or references in drafts.parents or drafts in references.parents:
        raise ValueError("Choose a separate draft directory outside the live references")
    changes = []
    files = sorted(drafts.rglob("*.md"))
    if not files:
        raise ValueError("No Markdown drafts found")
    for draft in files:
        relative = draft.relative_to(drafts)
        original = references / relative
        if drafts not in draft.resolve().parents or references not in original.resolve().parents:
            raise ValueError(f"Path leaves its reference directory: {relative}")
        text = draft.read_text(encoding="utf-8")
        if not text.strip():
            raise ValueError(f"Empty draft: {relative}")
        path = (REFERENCES / relative).as_posix()
        if any(char in path for char in '\t\n\r"\\'):
            raise ValueError(f"Unsupported filename: {relative}")
        exists = original.is_file()
        previous = original.read_text(encoding="utf-8") if exists else ""
        # A tab separates names containing spaces from optional diff timestamps.
        lines = difflib.unified_diff(
            previous.splitlines(keepends=True), text.splitlines(keepends=True),
            fromfile=("a/" + path + "\t") if exists else "/dev/null",
            tofile="b/" + path + "\t",
        )
        for line in lines:
            changes.append(line)
            if not line.endswith("\n"):
                changes.append("\n\\ No newline at end of file\n")
    return "".join(changes)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drafts", type=Path, help="Only the changed or new files, laid out as in references/")
    parser.add_argument("patch", type=Path, help="New .patch file outside the installed Skill")
    args = parser.parse_args()
    try:
        if args.patch.suffix != ".patch" or (ROOT / REFERENCES).parent in args.patch.resolve().parents:
            raise ValueError("Choose a .patch output outside the installed Skill")
        patch = prepare_patch(ROOT, args.drafts)
        if not patch:
            print("Drafts match the current references; no patch generated.")
            return
        with args.patch.open("x", encoding="utf-8", newline="\n") as output:
            output.write(patch)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Update preview failed: {error}\n")
    print(f"Review {args.patch}, then use git apply --check and git apply from the repository root.")


if __name__ == "__main__":
    main()
