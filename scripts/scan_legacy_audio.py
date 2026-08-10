from __future__ import annotations

import re
from pathlib import Path

from pptx import Presentation

gamma = Path("data/output/gamma")
files = sorted(
    f
    for f in gamma.glob("lesson_*_*.pptx")
    if "_original" not in f.name and "regen" not in f.name
)

print("Lesson | legacy a_/b_ MP3 | total MP3 | affected slides")
print("-" * 60)
needs_fix: list[int] = []
for path in files:
    match = re.search(r"lesson_(\d+)_", path.name, re.I)
    if not match:
        continue
    lesson = int(match.group(1))
    presentation = Presentation(str(path))
    legacy = 0
    total = 0
    bad_slides: set[int] = set()
    for slide_index, slide in enumerate(presentation.slides):
        for shape in slide.shapes:
            name = shape.name or ""
            if not name.lower().endswith(".mp3"):
                continue
            total += 1
            if re.match(r"^[ab]_[a-z]", name.lower()):
                legacy += 1
                bad_slides.add(slide_index + 1)
    slides_text = ", ".join(str(n) for n in sorted(bad_slides)) or "-"
    status = "OK" if legacy == 0 else "NEEDS FIX"
    print(f"L{lesson:2d}    | {legacy:4d}             | {total:4d}      | {slides_text}  {status}")
    if legacy:
        needs_fix.append(lesson)

print()
print("Lessons needing re-audio:", needs_fix or "none")
