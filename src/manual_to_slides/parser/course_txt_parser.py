from __future__ import annotations

import re
from pathlib import Path

from manual_to_slides.models import Lesson, SlideContent, TimeBlock
from manual_to_slides.utils.text import infer_image_keywords, normalize_whitespace

_LESSON_HEADER = re.compile(r"^LESSON\s+(?P<number>\d+)\s*$", re.IGNORECASE)
_SLIDE_HEADER = re.compile(
    r"\[SLIDE\s+(?P<number>\d+):\s*(?P<label>[^\]]+)\]\s*DISPLAY ON SLIDE:\s*",
    re.IGNORECASE,
)
_DO_NOT_DISPLAY = re.compile(
    r"(?:\[)?Do not display[^.\]]*(?:bracketed|racketed)[^.\]]*\.?\]?",
    re.IGNORECASE | re.DOTALL,
)
_NOTES_SPLIT = re.compile(r"NOTES:\s*", re.IGNORECASE)
_SECTION_LABELS = ("Core Structures", "High-Frequency Words", "Lesson Goals")


def is_course_txt(path: str | Path) -> bool:
    path = Path(path)
    if path.suffix.lower() != ".txt":
        return False
    if re.search(r"course\s*1\s*[-–—]?\s*10", path.stem, re.IGNORECASE):
        return True
    text = path.read_text(encoding="utf-8", errors="replace")[:4000]
    return "DISPLAY ON SLIDE:" in text and "LESSON 1" in text.upper()


class CourseTxtParser:
    """Parse Course1-10.txt slide-by-slide content for Gamma generation."""

    def __init__(self, txt_path: str | Path) -> None:
        self.txt_path = Path(txt_path)
        self.text = self.txt_path.read_text(encoding="utf-8", errors="replace")
        self._lessons = self._parse_all()

    def lesson_numbers(self) -> list[int]:
        return sorted(self._lessons)

    def parse_lesson(self, lesson_number: int = 1) -> Lesson:
        data = self._lessons.get(lesson_number)
        if data is None:
            raise ValueError(f"Lesson {lesson_number} not found in {self.txt_path.name}")
        return self._to_lesson(lesson_number, data)

    def _parse_all(self) -> dict[int, dict]:
        chunks = re.split(r"=+\s*", self.text)
        lessons: dict[int, dict] = {}
        for chunk in chunks:
            chunk = chunk.strip()
            if not chunk:
                continue
            header = _LESSON_HEADER.match(chunk.splitlines()[0].strip())
            if not header:
                continue
            number = int(header.group("number"))
            slides: list[dict] = []
            headers = list(_SLIDE_HEADER.finditer(chunk))
            for index, match in enumerate(headers):
                end = headers[index + 1].start() if index + 1 < len(headers) else len(chunk)
                body, teacher_notes = parse_slide_block(chunk[match.end() : end])
                slides.append(
                    {
                        "number": int(match.group("number")),
                        "label": match.group("label").strip(),
                        "body": body,
                        "lines": split_display_lines(body),
                        "teacher_notes": teacher_notes,
                    }
                )
            slides.sort(key=lambda item: item["number"])
            title = _lesson_title(slides)
            lessons[number] = {"title": title, "slides": slides}
        return lessons

    def _to_lesson(self, lesson_number: int, data: dict) -> Lesson:
        blocks: list[TimeBlock] = []
        slide_lines: list[list[str]] = []
        slide_labels: list[str] = []
        for slide in data["slides"]:
            slide_labels.append(slide["label"])
            slide_lines.append(slide["lines"])
            blocks.append(
                TimeBlock(
                    label=f"slide-{slide['number']}",
                    start_min=slide["number"],
                    end_min=slide["number"],
                    title=slide["label"],
                    slides=[
                        SlideContent(
                            title=slide["label"],
                            student_text="\n".join(slide["lines"]),
                            teacher_notes=slide.get("teacher_notes", ""),
                            keywords=infer_image_keywords(slide["label"], slide["body"]),
                            time_block=f"slide-{slide['number']}",
                            slide_index=slide["number"],
                        )
                    ],
                )
            )
        return Lesson(
            number=lesson_number,
            title=data["title"],
            time_blocks=blocks,
            source_format="course_txt",
            slide_lines=slide_lines,
            slide_labels=slide_labels,
        )


def parse_slide_block(block: str) -> tuple[str, str]:
    """Split slide tail text into DISPLAY body and optional NOTES section."""
    notes = ""
    if _NOTES_SPLIT.search(block):
        body_part, notes = _NOTES_SPLIT.split(block, maxsplit=1)
    else:
        body_part = block
    body = normalize_whitespace(_DO_NOT_DISPLAY.sub("", body_part).strip())
    return body, notes.strip()


def split_display_lines(text: str) -> list[str]:
    """Split DISPLAY ON SLIDE text into one line per visible item."""
    text = normalize_whitespace(text)
    if not text:
        return []

    if "High-Frequency Words" in text:
        before, after = text.split("High-Frequency Words", 1)
        lines = _split_display_chunk(before)
        words = after.strip().split()
        if words:
            lines.append(" / ".join(words))
        return [line for line in lines if line]

    return _split_display_chunk(text)


def _split_display_chunk(text: str) -> list[str]:
    text = text.strip()
    if not text:
        return []

    for label in _SECTION_LABELS:
        if text.startswith(label):
            text = text[len(label) :].strip()

    if text.lower() == "break time":
        return ["Break Time"]

    sentences = re.findall(r"[^.!?]+[.!?]", text)
    sentences = [part.strip() for part in sentences if part.strip()]
    if len(sentences) > 1:
        return sentences

    if re.search(r"\bA[: ]", text, re.IGNORECASE):
        parts = re.split(r"(?=\bA[: ])", text, flags=re.IGNORECASE)
        parts = [part.strip() for part in parts if part.strip()]
        if len(parts) > 1:
            return parts

    if "___" in text or re.search(r"\b\w+_+\b", text):
        parts = re.split(
            r"\s+(?=(?:I |You |We |He |She |They |This |It |in the |on the |at the |a cup |go to |Tea |What |Where |Who |When |How |If |Which |Yesterday |Today |Tomorrow ))",
            text,
        )
        parts = [part.strip() for part in parts if part.strip()]
        if len(parts) > 1:
            return parts

    if " / " in text:
        return [part.strip() for part in text.split(" / ") if part.strip()]

    return [text]


def _lesson_title(slides: list[dict]) -> str:
    if not slides:
        return "Lesson"
    cover = slides[0]["body"]
    match = re.match(
        r"Lesson\s+\d+\s+(.+?)(?:\.\s*We learn|\.\s*$)",
        cover,
        re.IGNORECASE,
    )
    if match:
        return match.group(1).strip(" .")
    return cover[:60]
