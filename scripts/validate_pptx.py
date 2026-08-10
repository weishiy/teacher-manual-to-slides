"""Validate PPTX package relationships and media parts."""
from __future__ import annotations

import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"


def validate_pptx(path: Path) -> list[str]:
    issues: list[str] = []
    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        rel_files = sorted(n for n in names if n.endswith(".rels"))
        for rel_file in rel_files:
            root = ET.fromstring(archive.read(rel_file))
            base = rel_file[: -len(".rels")] if rel_file.endswith(".rels") else ""
            if base.endswith(".rels"):
                base = ""
            else:
                base = base.rsplit("/", 1)[0] + "/" if "/" in base else ""
            for rel in root.findall(f"{{{REL_NS}}}Relationship"):
                target = rel.get("Target", "")
                if target.startswith("http"):
                    continue
                resolved = (Path(base) / target).as_posix()
                while "/../" in resolved or resolved.startswith("../"):
                    parts: list[str] = []
                    for part in resolved.split("/"):
                        if part == "..":
                            if parts:
                                parts.pop()
                        elif part and part != ".":
                            parts.append(part)
                    resolved = "/".join(parts)
                if resolved not in names:
                    issues.append(f"missing target {resolved} from {rel_file}")
        ct = archive.read("[Content_Types].xml").decode("utf-8", "ignore")
        for name in names:
            if name.startswith("ppt/media/") and name.lower().endswith(".mp3"):
                base = name.rsplit("/", 1)[-1]
                if base not in ct:
                    issues.append(f"mp3 not in [Content_Types].xml: {name}")
    return issues


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "data/output/gamma")
    files = sorted(root.glob("lesson_*.pptx"))
    for path in files:
        issues = validate_pptx(path)
        label = path.name[:45]
        if issues:
            print(f"FAIL {label} ({len(issues)} issues)")
            for issue in issues[:5]:
                print(f"  - {issue}")
        else:
            print(f"OK   {label}")


if __name__ == "__main__":
    main()
