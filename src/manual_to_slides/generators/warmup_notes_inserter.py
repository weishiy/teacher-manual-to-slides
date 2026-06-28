from __future__ import annotations

import re
from pathlib import Path

from pptx import Presentation

from manual_to_slides.models import TimeBlock
from manual_to_slides.parser.docx_parser import DocxParser
from manual_to_slides.utils.text import (
    find_best_lesson_index,
    find_next_lesson_index,
    is_break_line,
    normalize_whitespace,
    parse_time_block_header,
)


def _lesson_paragraphs(docx_path: Path) -> list[str]:
    from docx import Document

    paragraphs = [normalize_whitespace(p.text) for p in Document(str(docx_path)).paragraphs]
    return [p for p in paragraphs if p]


def extract_opening_block_raw(docx_path: str | Path, lesson_number: int) -> str:
    """Return raw manual text for the first time block starting at minute 0."""
    paragraphs = _lesson_paragraphs(Path(docx_path))
    start_idx = find_best_lesson_index(paragraphs, lesson_number)
    if start_idx is None:
        raise ValueError(f"Lesson {lesson_number} not found.")

    end_idx = find_next_lesson_index(paragraphs, start_idx, lesson_number)
    lines = paragraphs[start_idx + 1 : end_idx]

    block_lines: list[str] = []
    collecting = False
    for line in lines:
        if is_break_line(line):
            continue

        header = parse_time_block_header(line)
        if header:
            start_min, _end_min, _title = header
            if start_min == 0:
                collecting = True
                block_lines = [line]
                continue
            if collecting:
                break
            continue

        if collecting:
            block_lines.append(line)

    if not block_lines:
        raise ValueError(f"No opening block found for Lesson {lesson_number}.")

    return "\n".join(block_lines).strip()


def format_opening_notes(block: TimeBlock, raw_manual: str) -> str:
    """Merge raw manual opening text with parsed student lines from supplements."""
    slide = block.slides[0]
    notes = raw_manual.strip()
    student_text = slide.student_text.strip()
    if student_text and student_text not in notes:
        notes = f"{notes}\n{student_text}" if notes else student_text
    return notes.strip()


def find_lesson_pptx(output_dir: Path, lesson_number: int) -> Path | None:
    matches = sorted(output_dir.glob(f"lesson_{lesson_number}_*.pptx"))
    if matches:
        return matches[0]
    alt = sorted(output_dir.glob(f"Lesson {lesson_number} *.pptx"))
    return alt[0] if alt else None


def insert_warmup_notes(
    docx_path: str | Path,
    pptx_path: str | Path,
    *,
    slide_index: int = 2,
) -> Path:
    """Insert manual opening-block text into speaker notes on the warm-up slide."""
    docx_path = Path(docx_path)
    pptx_path = Path(pptx_path)
    lesson_match = re.search(r"(?:lesson_(\d+)_|Lesson\s+(\d+)\s)", pptx_path.name, re.IGNORECASE)
    if not lesson_match:
        raise ValueError(f"Could not infer lesson number from {pptx_path.name}")
    lesson_number = int(lesson_match.group(1) or lesson_match.group(2))

    parser = DocxParser(docx_path)
    lesson = parser.parse_lesson(lesson_number)
    opening_block = next(block for block in lesson.time_blocks if block.start_min == 0)
    raw_manual = extract_opening_block_raw(docx_path, lesson_number)
    notes_text = format_opening_notes(opening_block, raw_manual)

    presentation = Presentation(str(pptx_path))
    if slide_index < 0 or slide_index >= len(presentation.slides):
        raise ValueError(f"Slide index {slide_index + 1} out of range for {pptx_path.name}")

    slide = presentation.slides[slide_index]
    notes_frame = slide.notes_slide.notes_text_frame
    notes_frame.text = notes_text
    presentation.save(str(pptx_path))
    return pptx_path


def insert_warmup_notes_batch(
    docx_path: str | Path,
    output_dir: str | Path,
    lesson_numbers: list[int],
    *,
    slide_index: int = 2,
) -> list[Path]:
    output_dir = Path(output_dir)
    updated: list[Path] = []
    for lesson_number in lesson_numbers:
        pptx_path = find_lesson_pptx(output_dir, lesson_number)
        if pptx_path is None:
            continue
        updated.append(
            insert_warmup_notes(
                docx_path,
                pptx_path,
                slide_index=slide_index,
            )
        )
    return updated
