from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from docx import Document

from manual_to_slides.models import Lesson, SlideContent, TimeBlock
from manual_to_slides.parser.lesson_enrichment import enrich_lesson
from manual_to_slides.utils.text import (
    LESSON_SECTION_END_MARKERS,
    extract_demo_english_line,
    extract_keywords,
    extract_student_response_line,
    find_best_lesson_index,
    find_next_lesson_index,
    infer_image_keywords,
    is_break_line,
    is_english_student_line,
    is_keyword_line,
    is_mostly_chinese,
    is_student_line,
    is_teacher_instruction_line,
    is_teacher_line,
    match_lesson_header,
    normalize_whitespace,
    parse_time_block_header,
    strip_label_prefix,
    STUDENT_LABELS,
    TEACHER_LABELS,
)


@dataclass
class _DraftSlide:
    student_lines: list[str] = field(default_factory=list)
    teacher_lines: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    title: str = ""


@dataclass
class _DraftBlock:
    label: str
    start_min: int
    end_min: int
    title: str = ""
    slides: list[_DraftSlide] = field(default_factory=list)


class DocxParser:
    """Parse messy bilingual teacher manuals into structured lessons."""

    def __init__(self, docx_path: str | Path) -> None:
        self.docx_path = Path(docx_path)
        self.document = Document(str(self.docx_path))

    def parse_lesson(self, lesson_number: int = 1) -> Lesson:
        paragraphs = [normalize_whitespace(p.text) for p in self.document.paragraphs]
        paragraphs = [p for p in paragraphs if p]

        start_idx = self._find_lesson_start(paragraphs, lesson_number)
        if start_idx is None:
            raise ValueError(f"Lesson {lesson_number} not found in {self.docx_path.name}")

        end_idx = self._find_lesson_end(paragraphs, start_idx, lesson_number)
        lesson_lines = self._trim_lesson_lines(paragraphs[start_idx:end_idx])
        lesson_title = self._extract_lesson_title(lesson_lines[0], lesson_number)

        blocks = self._parse_time_blocks(lesson_lines[1:])
        if not blocks:
            raise ValueError(
                f"No time blocks found for Lesson {lesson_number}. "
                "Expected headers like '0-5 minutes' or '⏰ 0–5分钟'."
            )

        return enrich_lesson(
            Lesson(number=lesson_number, title=lesson_title, time_blocks=blocks)
        )

    def _find_lesson_start(self, paragraphs: list[str], lesson_number: int) -> int | None:
        return find_best_lesson_index(paragraphs, lesson_number)

    def _find_lesson_end(
        self, paragraphs: list[str], start_idx: int, lesson_number: int
    ) -> int:
        next_lesson = find_next_lesson_index(paragraphs, start_idx, lesson_number)
        for idx in range(start_idx + 1, next_lesson):
            line = paragraphs[idx]
            if any(marker in line for marker in LESSON_SECTION_END_MARKERS):
                return idx
        return next_lesson

    def _trim_lesson_lines(self, lines: list[str]) -> list[str]:
        trimmed: list[str] = []
        for line in lines:
            if any(marker in line for marker in LESSON_SECTION_END_MARKERS):
                break
            trimmed.append(line)
        return trimmed

    def _extract_lesson_title(self, header_line: str, lesson_number: int) -> str:
        match = match_lesson_header(header_line)
        if not match:
            return f"Lesson {lesson_number}"
        title = (match.group("title") or "").strip(" :-–—|｜")
        return title or f"Lesson {lesson_number}"

    def _parse_time_blocks(self, lines: list[str]) -> list[TimeBlock]:
        draft_blocks: list[_DraftBlock] = []
        current_block: _DraftBlock | None = None
        current_slide: _DraftSlide | None = None
        active_section: str | None = None

        def start_block(start: int, end: int, title: str) -> None:
            nonlocal current_block, current_slide, active_section
            label = f"{start}-{end} minutes"
            current_block = _DraftBlock(label=label, start_min=start, end_min=end, title=title)
            draft_blocks.append(current_block)
            current_slide = _DraftSlide(title=title or label)
            current_block.slides.append(current_slide)
            active_section = None

        for line in lines:
            if is_break_line(line):
                continue

            block_header = parse_time_block_header(line)
            if block_header:
                start, end, title = block_header
                start_block(start, end, title)
                continue

            if current_block is None:
                continue

            if is_teacher_line(line):
                active_section = "teacher"
                payload = strip_label_prefix(line, TEACHER_LABELS) or ""
                if payload:
                    current_slide.teacher_lines.append(payload)
                continue

            student_response = extract_student_response_line(line)
            if student_response:
                current_slide.student_lines.append(student_response)
                active_section = "student"
                continue

            if is_student_line(line):
                active_section = "student"
                payload = strip_label_prefix(line, STUDENT_LABELS) or ""
                if payload:
                    current_slide.student_lines.append(payload)
                continue

            if is_keyword_line(line):
                current_slide.keywords.extend(extract_keywords(line))
                continue

            demo_english = extract_demo_english_line(line)
            if demo_english:
                current_slide.student_lines.append(demo_english)
                active_section = "student"
                continue

            if line.lower() in {"---", "***", "• • •"}:
                current_slide = _DraftSlide(title=current_block.title or current_block.label)
                current_block.slides.append(current_slide)
                active_section = None
                continue

            if is_english_student_line(line):
                current_slide.student_lines.append(line)
                active_section = "student"
                continue

            if is_teacher_instruction_line(line):
                current_slide.teacher_lines.append(line)
                active_section = "teacher"
                continue

            if active_section == "teacher":
                current_slide.teacher_lines.append(line)
            elif active_section == "student":
                current_slide.student_lines.append(line)
            else:
                current_slide.teacher_lines.append(line)

        finalized = [self._finalize_block(block) for block in draft_blocks]
        return finalized

    def _finalize_block(self, draft: _DraftBlock) -> TimeBlock:
        slides: list[SlideContent] = []
        draft_slides = draft.slides or [_DraftSlide(title=draft.title or draft.label)]

        for index, draft_slide in enumerate(draft_slides, start=1):
            student_text = "\n".join(draft_slide.student_lines).strip()
            teacher_notes = "\n".join(draft_slide.teacher_lines).strip()
            title = draft_slide.title or draft.title or draft.label

            if not student_text or student_text == title or is_mostly_chinese(student_text):
                student_text = ""

            if not student_text and not teacher_notes and not title:
                continue

            keywords = draft_slide.keywords or infer_image_keywords(title, student_text, teacher_notes)
            slides.append(
                SlideContent(
                    title=title,
                    student_text=student_text,
                    teacher_notes=teacher_notes,
                    keywords=keywords,
                    time_block=draft.label,
                    slide_index=index,
                )
            )

        if not slides and draft.title:
            slides.append(
                SlideContent(
                    title=draft.title,
                    student_text="",
                    teacher_notes="",
                    keywords=infer_image_keywords(draft.title),
                    time_block=draft.label,
                    slide_index=1,
                )
            )

        return TimeBlock(
            label=draft.label,
            start_min=draft.start_min,
            end_min=draft.end_min,
            title=draft.title,
            slides=slides,
        )
