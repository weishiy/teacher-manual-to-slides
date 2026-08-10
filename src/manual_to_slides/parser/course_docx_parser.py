from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from docx import Document
from docx.table import Table

from manual_to_slides.models import Lesson, SlideContent, TimeBlock
from manual_to_slides.utils.text import (
    find_best_lesson_index,
    find_next_lesson_index,
    infer_image_keywords,
    match_lesson_header,
    normalize_whitespace,
)

_FILL_SHORT = re.compile(r"_{3,}")
_FILL_LONG = re.compile(r"_{5,}")
_ENGLISH_LINE = re.compile(r"[A-Za-z]{2,}")
_META_MARKERS = ("主题", "Subtitle", "高频词")


@dataclass
class _LessonSlice:
    number: int
    title: str
    paragraphs: list[str] = field(default_factory=list)
    tables: list[str] = field(default_factory=list)


def is_course_docx(docx_path: str | Path) -> bool:
    """True when the file uses the Course 1–10 vocabulary/sentence layout."""
    path = Path(docx_path)
    if re.search(r"course\s*1\s*[-–—]?\s*10", path.stem, re.IGNORECASE):
        return True
    document = Document(str(path))
    for table in document.tables[:4]:
        text = _flatten_table(table)
        if "主题" in text and "Subtitle" in text:
            return True
    return False


class CourseDocxParser:
    """Parse Course1-10.docx slide vocabulary and sentence lists."""

    def __init__(self, docx_path: str | Path) -> None:
        self.docx_path = Path(docx_path)
        self.document = Document(str(self.docx_path))
        self._paragraphs = [
            normalize_whitespace(p.text)
            for p in self.document.paragraphs
            if normalize_whitespace(p.text)
        ]
        self._slices = self._build_slices()

    def parse_lesson(self, lesson_number: int = 1) -> Lesson:
        slice_ = self._slices.get(lesson_number)
        if slice_ is None:
            raise ValueError(
                f"Course {lesson_number} not found in {self.docx_path.name}"
            )
        return self._lesson_from_slice(slice_)

    def lesson_numbers(self) -> list[int]:
        return sorted(self._slices)

    def _build_slices(self) -> dict[int, _LessonSlice]:
        headers: list[tuple[int, int, str]] = []
        for idx, line in enumerate(self._paragraphs):
            match = match_lesson_header(line)
            if not match:
                continue
            if find_best_lesson_index(self._paragraphs, int(match.group("number"))) != idx:
                continue
            number = int(match.group("number"))
            title = (match.group("title") or "").strip(" :-–—|｜")
            title = re.sub(r"[（(].*?[)）]\s*$", "", title).strip()
            headers.append((idx, number, title or f"Lesson {number}"))

        slices: dict[int, _LessonSlice] = {}
        for pos, (start_idx, number, title) in enumerate(headers):
            end_idx = (
                headers[pos + 1][0]
                if pos + 1 < len(headers)
                else len(self._paragraphs)
            )
            slices[number] = _LessonSlice(
                number=number,
                title=title,
                paragraphs=self._paragraphs[start_idx + 1 : end_idx],
            )

        table_groups = self._group_tables()
        for number, texts in table_groups.items():
            if number in slices:
                slices[number].tables = texts
        return slices

    def _group_tables(self) -> dict[int, list[str]]:
        groups: list[list[str]] = []
        current: list[str] = []
        for table in self.document.tables:
            text = _flatten_table(table)
            if _is_meta_table(text):
                if current:
                    groups.append(current)
                current = [text]
            else:
                if current:
                    current.append(text)
        if current:
            groups.append(current)

        return {index + 1: group for index, group in enumerate(groups)}

    def _lesson_from_slice(self, slice_: _LessonSlice) -> Lesson:
        meta = _parse_meta(slice_.tables[0]) if slice_.tables else {}
        content_tables = slice_.tables[1:]
        slots = _assign_table_slots(content_tables)

        pattern_lines = _pattern_lines(slice_.paragraphs)
        writing_lines = _writing_lines(slice_.paragraphs)
        warm_lines = _warm_lines(slice_.paragraphs)
        practice_lines = _practice_lines(slice_.paragraphs)

        theme = meta.get("theme") or " / ".join(pattern_lines[:4])
        subtitle = meta.get("subtitle") or slice_.title
        hf_words = meta.get("hf_words") or "the / a / in / on / at / to / of"

        blocks = [
            _block(0, 5, "Warm-up", warm_lines or _lines_from_tables(slots.get("warm")) or practice_lines[:2] or ["I am here."]),
            _block(5, 15, "Review", _lines_from_tables(slots.get("review")) or practice_lines[:4]),
            _block(15, 35, "Patterns", pattern_lines or _lines_from_tables(slots.get("patterns"))),
            _block(20, 40, "High-frequency words", _lines_from_tables(slots.get("hf")) or _hf_example_lines(slots.get("patterns"))),
            _block(35, 50, "Rapid Q&A", _lines_from_tables(slots.get("rapid"))),
            _block(45, 55, "Summary", _lines_from_tables(slots.get("summary")) or practice_lines[-4:]),
            _block(70, 85, "Real-life practice", _lines_from_tables(slots.get("real_life"))),
            _block(75, 90, "Mini story", _lines_from_tables(slots.get("micro"))),
            _block(90, 105, "Reading", _lines_from_tables(slots.get("reading"))),
            _block(
                105,
                115,
                "Writing",
                writing_lines or _writing_from_tables(slots.get("writing")),
            ),
            _block(
                115,
                120,
                "Closing",
                _lines_from_tables(slots.get("closing")) or ["We are here.", "See you in the next class."],
            ),
        ]
        _merge_missing_practice(blocks, practice_lines)

        lesson = Lesson(
            number=slice_.number,
            title=slice_.title,
            time_blocks=blocks,
            theme=theme,
            subtitle=subtitle,
            hf_words=hf_words,
            pattern_lines=pattern_lines[:4],
            source_format="course",
        )
        return lesson


def _flatten_table(table: Table) -> str:
    parts: list[str] = []
    for row in table.rows:
        for cell in row.cells:
            text = normalize_whitespace(cell.text.replace("\n", " / "))
            if text:
                parts.append(text)
    return " | ".join(parts)


def _is_meta_table(text: str) -> bool:
    return text.startswith("主题") or (
        "主题" in text and "Subtitle" in text and "高频词" in text
    )


def _parse_meta(text: str) -> dict[str, str]:
    theme = subtitle = hf_words = ""
    body = text
    if "主题" in body:
        body = body.split("主题", 1)[1]
    if "Subtitle" in body:
        theme_part, rest = body.split("Subtitle", 1)
        theme = theme_part.strip(" /|")
        if "高频词" in rest:
            subtitle, hf_part = rest.split("高频词", 1)
            subtitle = subtitle.strip(" /|")
            hf_words = hf_part.strip(" /|")
        else:
            subtitle = rest.strip(" /|")
    elif body.strip():
        theme = body.strip(" /|")
    return {"theme": theme, "subtitle": subtitle, "hf_words": hf_words}


def _split_cell_lines(text: str) -> list[str]:
    lines: list[str] = []
    for part in re.split(r"\s*/\s*|\s*\|\s*", text):
        cleaned = part.strip()
        if cleaned and _ENGLISH_LINE.search(cleaned):
            lines.append(cleaned)
    return lines


def _lines_from_tables(texts: list[str] | str | None) -> list[str]:
    if not texts:
        return []
    if isinstance(texts, str):
        texts = [texts]
    lines: list[str] = []
    for text in texts:
        lines.extend(_split_cell_lines(text))
    deduped: list[str] = []
    seen: set[str] = set()
    for line in lines:
        key = line.lower()
        if key in seen:
            continue
        seen.add(key)
        deduped.append(line)
    return deduped


def _assign_table_slots(content_tables: list[str]) -> dict[str, list[str]]:
    if not content_tables:
        return {}

    slots: dict[str, list[str]] = {}
    remaining = list(content_tables)

    closing_idx = next(
        (i for i, text in enumerate(remaining) if "see you in the next class" in text.lower()),
        None,
    )
    if closing_idx is not None:
        slots["closing"] = [remaining.pop(closing_idx)]

    if len(remaining) >= 3:
        slots["reading"] = [remaining.pop(-1)]
        slots["micro"] = [remaining.pop(-1)]

    if remaining:
        slots["warm"] = [remaining.pop(0)]
    if remaining:
        slots["rapid"] = [remaining.pop(0)]
    if remaining:
        slots["patterns"] = [remaining.pop(0)]
    if remaining:
        slots["real_life"] = remaining[:-1] if len(remaining) > 1 else remaining
        if len(remaining) > 1:
            slots["summary"] = [remaining[-1]]
    return slots


def _pattern_lines(paragraphs: list[str]) -> list[str]:
    lines: list[str] = []
    for line in paragraphs:
        if _FILL_SHORT.search(line) and _ENGLISH_LINE.search(line):
            for part in re.split(r"\t+|\s{2,}", line):
                part = part.strip()
                if part and _FILL_SHORT.search(part):
                    lines.append(part)
    return lines


def _writing_lines(paragraphs: list[str]) -> list[str]:
    lines: list[str] = []
    for line in paragraphs:
        if _FILL_LONG.search(line):
            for part in re.split(r"\t+|\s{2,}", line):
                part = part.strip()
                if part and _FILL_LONG.search(part):
                    lines.append(part)
    return lines


def _warm_lines(paragraphs: list[str]) -> list[str]:
    lines: list[str] = []
    for line in paragraphs[:8]:
        if _FILL_SHORT.search(line):
            continue
        if "目标词" in line:
            continue
        if "Together" in line or "全班" in line or "停3秒" in line or "听" in line:
            cleaned = re.sub(r"(停3秒|听|全班跟读)", "", line).strip()
            if cleaned and _ENGLISH_LINE.search(cleaned):
                lines.append(cleaned)
            continue
        if _looks_like_sentence(line) and len(line) < 80:
            lines.append(line)
    return lines[:3]


def _practice_lines(paragraphs: list[str]) -> list[str]:
    lines: list[str] = []
    for line in paragraphs:
        if _FILL_SHORT.search(line) or _FILL_LONG.search(line):
            continue
        if "目标词" in line:
            continue
        if "Together" in line or "全班" in line or "停3秒" in line:
            continue
        for part in re.split(r"\t+|\s{2,}", line):
            part = part.strip()
            if _looks_like_sentence(part):
                lines.append(part)
    return lines


def _looks_like_sentence(text: str) -> bool:
    if not _ENGLISH_LINE.search(text):
        return False
    if len(re.findall(r"[\u4e00-\u9fff]", text)) > len(re.findall(r"[A-Za-z]", text)):
        return False
    return bool(re.search(r"[.!?]$", text)) or len(text.split()) <= 8


def _hf_example_lines(pattern_tables: list[str] | None) -> list[str]:
    if not pattern_tables:
        return []
    text = pattern_tables[0]
    if "|" in text:
        parts = text.split("|", 1)
        if len(parts) == 2:
            return _split_cell_lines(parts[1])
    return []


def _writing_from_tables(texts: list[str] | None) -> list[str]:
    lines = _lines_from_tables(texts)
    return [line for line in lines if _FILL_LONG.search(line) or _FILL_SHORT.search(line)]


def _merge_missing_practice(blocks: list[TimeBlock], practice_lines: list[str]) -> None:
    if not practice_lines:
        return
    used = {
        line.strip().lower()
        for block in blocks
        for line in block.slides[0].student_text.splitlines()
        if line.strip()
    }
    missing = [line for line in practice_lines if line.strip().lower() not in used]
    if not missing:
        return
    target = next((block for block in blocks if block.start_min == 45), blocks[2])
    slide = target.slides[0]
    extra = "\n".join(missing)
    slide.student_text = f"{slide.student_text}\n{extra}".strip() if slide.student_text else extra


def _block(
    start: int,
    end: int,
    title: str,
    lines: list[str],
) -> TimeBlock:
    student_text = "\n".join(lines).strip()
    keywords = infer_image_keywords(title, student_text)
    slide = SlideContent(
        title=title,
        student_text=student_text,
        teacher_notes="",
        keywords=keywords,
        time_block=f"{start}-{end} minutes",
        slide_index=1,
    )
    return TimeBlock(
        label=f"{start}-{end} minutes",
        start_min=start,
        end_min=end,
        title=title,
        slides=[slide],
    )
