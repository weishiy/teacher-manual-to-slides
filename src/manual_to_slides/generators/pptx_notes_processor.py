from __future__ import annotations

import re
from pathlib import Path

from pptx import Presentation

from manual_to_slides.utils.text import is_english_student_line, is_mostly_chinese

_NOTE_MARKERS = (
    "💡",
    "板书",
    "Teacher notes",
    "（",
    "）",
    "老师",
    "中文",
    "全班",
    "重复",
    "慢速",
    "跟读",
    "巡视",
    "示范",
    "目标：",
    "主题：",
    "高频词",
    "Subtitle:",
    "Foundation Level",
    "ESL FOUNDATION",
    "Duration:",
    "Level:",
)


def _keep_on_slide(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return False
    if stripped.startswith("⏰"):
        return True
    if "[ 🔊 normal ]" in stripped or "[ 🐢 slower ]" in stripped:
        return True
    if "Lesson Goals" in stripped:
        return True
    if re.match(r"^Lesson\s+\d+\s*[–—-]", stripped, re.IGNORECASE):
        return True
    if is_mostly_chinese(stripped):
        return False
    if any(marker in stripped for marker in _NOTE_MARKERS):
        return False
    if re.search(r"[\u4e00-\u9fff]", stripped):
        return False
    if re.match(r"^LESSON\s+\d+$", stripped, re.IGNORECASE):
        return False
    if re.match(r"^[A-Z][^.\[\]]*:\s", stripped) and "[ 🔊" not in stripped:
        return False
    if is_english_student_line(stripped) and len(stripped) <= 120:
        return True
    if re.match(r"^[A-Z0-9][A-Za-z0-9 /&',-]{0,70}$", stripped) and "." not in stripped:
        return True
    return False


def split_visible_and_notes(text: str) -> tuple[list[str], list[str]]:
    on_slide: list[str] = []
    in_notes: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if _keep_on_slide(line):
            on_slide.append(line)
        else:
            in_notes.append(line)
    return on_slide, in_notes


def process_pptx(path: str | Path, output_path: str | Path | None = None) -> Path:
    """Move Chinese and helper text from slide bodies into speaker notes."""
    source = Path(path)
    target = Path(output_path) if output_path else source
    presentation = Presentation(str(source))

    for slide in presentation.slides:
        existing_notes: list[str] = []
        if slide.has_notes_slide:
            current = slide.notes_slide.notes_text_frame.text.strip()
            if current:
                existing_notes.append(current)

        collected_notes: list[str] = []
        for shape in slide.shapes:
            if not hasattr(shape, "text"):
                continue
            text = shape.text.strip()
            if not text:
                continue

            visible_lines, note_lines = split_visible_and_notes(text)
            if note_lines:
                collected_notes.extend(note_lines)

            if visible_lines != text.splitlines() and hasattr(shape, "text_frame"):
                shape.text = "\n".join(visible_lines)

        if collected_notes:
            notes_frame = slide.notes_slide.notes_text_frame
            merged = [*existing_notes, *collected_notes]
            notes_frame.text = "\n\n".join(part for part in merged if part.strip())

    presentation.save(str(target))
    return target
