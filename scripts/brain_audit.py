"""Audit the Second Brain for the brain-refine skill (SK-02).

Reports problems that brain-refine fixes: broken wikilinks, missing note
metadata, duplicate candidates, orphan notes, unfiled notes and inbox items.
Errors (broken links, missing metadata) make the exit code 1; the other
findings are warnings that need a human or agent decision.

Usage: python scripts/brain_audit.py [--root DIR] [--json]
"""
import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml

WIKILINK = re.compile(r"\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]")
REQUIRED = ("title", "created", "source", "requirements", "issues")
# Navigation and scaffolding files: never orphans, never duplicates.
STRUCTURAL = {"index.md", "log.md", "note-template.md", "README.md"}


def frontmatter(text):
    match = re.match(r"---\r?\n(.*?)\r?\n---(?:\r?\n|$)", text, re.DOTALL)
    if not match:
        return {}
    data = yaml.safe_load(match[1])
    return data if isinstance(data, dict) else {}


def normalise(title):
    return re.sub(r"[^a-z0-9]+", " ", str(title).lower()).strip()


def resolve(target, root, brain, notes_by_name):
    """Resolve a wikilink target the same way scripts/validate_docs.py does."""
    candidate = Path(target.strip().removesuffix(".md") + ".md")
    for path in (root / candidate, brain / candidate):
        if path.is_file():
            return path.resolve()
    if len(candidate.parts) == 1:
        matches = notes_by_name.get(candidate.name, [])
        if len(matches) == 1:
            return matches[0].resolve()
    return None


def audit(root):
    root = Path(root)
    brain = root / "brain"
    notes = sorted(brain.rglob("*.md"))
    notes_by_name = defaultdict(list)
    for note in notes:
        notes_by_name[note.name].append(note)
    sources = notes + sorted((root / "docs").rglob("*.md"))
    sources += sorted((root / "skills").glob("*/SKILL.md"))

    report = {"errors": {"broken_links": [], "metadata": []},
              "warnings": {"duplicates": [], "orphans": [], "unfiled": [],
                           "inbox": [], "no_outbound_links": []}}
    inbound = defaultdict(set)
    titles = defaultdict(list)

    for file in sources:
        text = file.read_text(encoding="utf-8-sig")
        rel = file.relative_to(root).as_posix()
        links = [t for t in WIKILINK.findall(text) if t != "..."]
        for target in links:
            resolved = resolve(target, root, brain, notes_by_name)
            if resolved is None:
                report["errors"]["broken_links"].append({"file": rel, "target": target})
            elif resolved != file.resolve():
                inbound[resolved].add(rel)
        if not file.is_relative_to(brain):
            continue
        if file.name == "note-template.md":
            continue
        data = frontmatter(text)
        missing = [key for key in REQUIRED if key not in data]
        if missing or not data.get("title") or not data.get("source"):
            report["errors"]["metadata"].append({"file": rel, "missing": missing or ["value"]})
        if file.name in STRUCTURAL:
            continue
        if data.get("title"):
            titles[normalise(data["title"])].append(rel)
        if not links:
            report["warnings"]["no_outbound_links"].append(rel)
        parts = file.relative_to(brain).parts
        if len(parts) == 1:
            report["warnings"]["unfiled"].append(rel)
        elif parts[0] == "inbox":
            report["warnings"]["inbox"].append(rel)

    for title, files in sorted(titles.items()):
        if len(files) > 1:
            report["warnings"]["duplicates"].append({"reason": f"same title '{title}'",
                                                     "files": files})
    for name, files in sorted(notes_by_name.items()):
        if len(files) > 1 and name not in STRUCTURAL:
            rels = [f.relative_to(root).as_posix() for f in files]
            if not any(set(rels) == set(d["files"]) for d in report["warnings"]["duplicates"]):
                report["warnings"]["duplicates"].append({"reason": f"same file name '{name}'",
                                                         "files": rels})
    for note in notes:
        if note.name in STRUCTURAL:
            continue
        if not inbound.get(note.resolve()):
            report["warnings"]["orphans"].append(note.relative_to(root).as_posix())
    return report


def render(report):
    lines = []
    for level in ("errors", "warnings"):
        for kind, items in report[level].items():
            status = "FAIL" if level == "errors" and items else ("WARN" if items else "PASS")
            lines.append(f"{status} {kind}: {len(items)}")
            for item in items:
                lines.append(f"  - {json.dumps(item) if isinstance(item, dict) else item}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".", help="repository root containing brain/")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    args = parser.parse_args(argv)
    if not (Path(args.root) / "brain").is_dir():
        print(f"FAIL no brain/ directory under {args.root}")
        return 2
    report = audit(args.root)
    print(json.dumps(report, indent=2) if args.json else render(report))
    return 1 if any(report["errors"].values()) else 0


if __name__ == "__main__":
    sys.exit(main())
