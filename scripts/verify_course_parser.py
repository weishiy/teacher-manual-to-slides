"""Quick sanity check for Course1-10.docx parsing."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from manual_to_slides.gamma_cli import resolve_input_docx
from manual_to_slides.parser import get_docx_parser


def main() -> int:
    docx = resolve_input_docx(None)
    parser = get_docx_parser(docx)
    print(f"input: {docx.name}")
    print(f"parser: {type(parser).__name__}")
    numbers = parser.lesson_numbers() if hasattr(parser, "lesson_numbers") else [1]
    print(f"lessons: {numbers}")

    checks = {
        2: ("I go to the shop.", "The pen is in the bag."),
        9: ("I will come tomorrow.", "If you want, sit here."),
        10: ("We can speak English.", "Yesterday I was at home."),
    }
    ok = True
    for lesson_number in numbers:
        lesson = parser.parse_lesson(lesson_number)
        english = "\n".join(
            slide.student_text for block in lesson.time_blocks for slide in block.slides
        )
        print(f"Lesson {lesson_number}: {lesson.title} ({lesson.source_format})")
        for number, phrases in checks.items():
            if number != lesson_number:
                continue
            for phrase in phrases:
                found = phrase in english
                print(f"  {'OK' if found else 'MISSING'}: {phrase}")
                ok = ok and found
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
