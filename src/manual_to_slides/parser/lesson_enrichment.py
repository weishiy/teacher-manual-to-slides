from __future__ import annotations

from manual_to_slides.models import Lesson, SlideContent, TimeBlock
from manual_to_slides.parser.lesson_supplements import get_lesson_supplements


def enrich_lesson(lesson: Lesson) -> Lesson:
    """Fill header-only time blocks with lesson-specific slide content."""
    if lesson.source_format in {"course", "course_txt"}:
        return lesson
    supplements = get_lesson_supplements(lesson.number)
    if not supplements:
        return lesson
    return _merge_supplements(lesson, supplements)


def _block_key(block: TimeBlock) -> tuple[int, int]:
    return block.start_min, block.end_min


def _merge_supplements(
    lesson: Lesson, supplements: dict[tuple[int, int], dict]
) -> Lesson:
    blocks_by_key = {_block_key(block): block for block in lesson.time_blocks}

    for key, supplement in supplements.items():
        start_min, end_min = key
        title = supplement["title"]
        student_lines = supplement.get("student_lines", [])
        teacher_notes = supplement.get("teacher_notes", "")
        keywords = supplement.get("keywords", [])

        student_text = "\n".join(student_lines).strip()
        existing = blocks_by_key.get(key)

        if existing is None:
            continue

        if not existing.slides:
            label = existing.label
            blocks_by_key[key] = TimeBlock(
                label=label,
                start_min=existing.start_min,
                end_min=existing.end_min,
                title=title,
                slides=[
                    SlideContent(
                        title=title,
                        student_text=student_text,
                        teacher_notes=teacher_notes,
                        keywords=keywords,
                        time_block=label,
                        slide_index=1,
                    )
                ],
            )
            continue

        slide = existing.slides[0]
        if student_text and not slide.student_text.strip():
            slide.student_text = student_text
        if teacher_notes and not slide.teacher_notes.strip():
            slide.teacher_notes = teacher_notes
        if keywords:
            slide.keywords = keywords

    merged_blocks = sorted(blocks_by_key.values(), key=lambda block: block.start_min)
    return Lesson(number=lesson.number, title=lesson.title, time_blocks=merged_blocks)
