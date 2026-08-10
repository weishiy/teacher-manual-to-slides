from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from pptx import Presentation

from manual_to_slides.parser.course_txt_parser import CourseTxtParser
from manual_to_slides.generators.warmup_notes_inserter import find_lesson_pptx


@dataclass(slots=True)
class SpeakerNotesReport:
    lesson_number: int
    pptx_path: Path
    slides_updated: int
    slides_without_notes: list[int]
    count_mismatch: bool


def _infer_lesson_number(pptx_path: Path) -> int:
    match = re.search(r"(?:lesson_(\d+)_|Lesson\s+(\d+)\s)", pptx_path.name, re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not infer lesson number from {pptx_path.name}")
    return int(match.group(1) or match.group(2))


def insert_speaker_notes(
    txt_path: str | Path,
    pptx_path: str | Path,
) -> SpeakerNotesReport:
    """Write Course1-10.txt NOTES sections into each slide's speaker notes."""
    txt_path = Path(txt_path)
    pptx_path = Path(pptx_path)
    lesson_number = _infer_lesson_number(pptx_path)
    lesson = CourseTxtParser(txt_path).parse_lesson(lesson_number)
    parsed_slides = lesson.slides

    presentation = Presentation(str(pptx_path))
    pptx_count = len(presentation.slides)
    parsed_count = len(parsed_slides)
    count_mismatch = parsed_count != pptx_count

    slides_updated = 0
    slides_without_notes: list[int] = []
    for index, slide_content in enumerate(parsed_slides):
        if index >= pptx_count:
            break
        notes_text = slide_content.teacher_notes.strip()
        if not notes_text:
            slides_without_notes.append(index + 1)
            continue

        slide = presentation.slides[index]
        notes_frame = slide.notes_slide.notes_text_frame
        notes_frame.text = notes_text
        slides_updated += 1

    presentation.save(str(pptx_path))
    return SpeakerNotesReport(
        lesson_number=lesson_number,
        pptx_path=pptx_path,
        slides_updated=slides_updated,
        slides_without_notes=slides_without_notes,
        count_mismatch=count_mismatch,
    )


def insert_speaker_notes_batch(
    txt_path: str | Path,
    output_dir: str | Path,
    lesson_numbers: list[int],
) -> list[SpeakerNotesReport]:
    output_dir = Path(output_dir)
    reports: list[SpeakerNotesReport] = []
    for lesson_number in lesson_numbers:
        pptx_path = find_lesson_pptx(output_dir, lesson_number)
        if pptx_path is None:
            continue
        reports.append(insert_speaker_notes(txt_path, pptx_path))
    return reports
