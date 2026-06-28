from __future__ import annotations

import re
from pathlib import Path

from pptx import Presentation

from manual_to_slides.generators.slide_format import is_slide_english_sentence, strip_audio_markers
from manual_to_slides.utils.text import is_mostly_chinese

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
    "minutes |",
    "分钟",
)


_TEACHING_PREFIXES = (
    "Now we ",
    "The teacher ",
    "We use ",
    "These ",
    "Language ",
    "Read each ",
    "Students ",
    "Watch the",
    "Point to",
    "Hold up",
    "Our first",
    "Simple, true",
    "Hear the",
    "Follow the",
    "Close the",
    "Take a short",
    "During the",
    "Try saying",
    "Notice small",
    "Coming up",
    "Light Conversation",
    "Extension Practice",
    "Real-Life",
    "Speak English",
    "Mini Story",
    "Listen ·",
    "Lock In",
    "Fill in",
    "Lesson 1 Complete",
    "High-Frequency Words",
    "Talk about",
    "Name things",
    "Make simple",
    "Identity ",
    "Naming things",
    "Simple negatives",
)


def _is_teaching_prose(line: str) -> bool:
    stripped = strip_audio_markers(line.strip())
    if not stripped:
        return True
    lower = stripped.lower()
    if any(stripped.startswith(prefix) for prefix in _TEACHING_PREFIXES):
        return True
    if any(phrase in lower for phrase in (" on the visible slide", " as a class", " step forward")):
        return True
    if len(stripped.split()) > 14 and "?" not in stripped:
        return True
    return False


def _keep_on_slide(line: str) -> bool:
    stripped = strip_audio_markers(line.strip())
    if not stripped:
        return False
    if _is_teaching_prose(stripped):
        return False
    if stripped.startswith("⏰") or "分钟" in stripped:
        return False
    if "[ 🔊 normal ]" in line or "[ 🐢 slower ]" in line:
        return False
    if "Lesson Goals" in stripped:
        return True
    if re.match(r"^Lesson\s+\d+\s*[–—-]", stripped, re.IGNORECASE):
        return True
    if is_mostly_chinese(stripped) or re.search(r"[\u4e00-\u9fff]", stripped):
        return False
    if any(marker in stripped for marker in _NOTE_MARKERS):
        return False
    if re.match(r"^LESSON\s+\d+$", stripped, re.IGNORECASE):
        return False
    if re.match(r"^[A-Z][^.\[\]]*:\s", stripped):
        return False
    if stripped == "Break Time":
        return True
    if stripped.lower() in {"the", "a", "in", "on", "at", "to", "of"}:
        return True
    if re.fullmatch(r"[a-z/ ]+", stripped) and "/" in stripped:
        return True
    if re.fullmatch(r"I am ___|You are ___|This is ___|It is not ___", stripped):
        return True
    if is_slide_english_sentence(stripped):
        return True
    return False

def split_visible_and_notes(text: str) -> tuple[list[str], list[str]]:
    on_slide: list[str] = []
    in_notes: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue

        cleaned = strip_audio_markers(line)
        if "[ 🔊 normal ]" in line or "[ 🐢 slower ]" in line:
            if cleaned and cleaned != line:
                in_notes.append(line)

        if _keep_on_slide(cleaned):
            on_slide.append(cleaned)
        else:
            in_notes.append(line)
    return on_slide, in_notes


def process_pptx(path: str | Path, output_path: str | Path | None = None) -> Path:
    """Keep only English practice sentences on slides; move everything else to notes."""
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

            if hasattr(shape, "text_frame"):
                shape.text = "\n".join(visible_lines)

        if collected_notes:
            notes_frame = slide.notes_slide.notes_text_frame
            merged = [*existing_notes, *collected_notes]
            notes_frame.text = "\n\n".join(part for part in merged if part.strip())

    presentation.save(str(target))
    return target
