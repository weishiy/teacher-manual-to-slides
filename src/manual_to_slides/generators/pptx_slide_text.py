from __future__ import annotations

import re
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.util import Pt

_ICON_CHARS = frozenset({"🔊", "🐢"})
_MIN_TEXT_FONT_PT = 25.0
_MAX_TEXT_FONT_PT = 25.0
_MIN_FIT_FONT_PT = 18.0
_TITLE_FONT_PT = 36.0
_NORMAL_SLOW_PATTERN = re.compile(r"\bNormal\b|\bSlow\b", re.IGNORECASE)


def adaptive_font_pt(line_count: int, max_line_len: int, *, audio_icons: int = 0) -> float:
    """Pick a readable font size that keeps dense slides on-screen."""
    if line_count <= 4 and max_line_len <= 45:
        size = 25.0
    elif line_count <= 5 and max_line_len <= 55:
        size = 23.0
    elif line_count <= 6:
        size = 21.0
    elif line_count <= 8:
        size = 20.0
    elif line_count <= 10:
        size = 18.0
    else:
        size = 18.0

    if max_line_len > 70:
        size = min(size, 20.0)
    if audio_icons >= 6:
        size = min(size, 18.0)
    elif audio_icons >= 3:
        size = min(size, 20.0)
    return max(_MIN_FIT_FONT_PT, size)


def _is_icon_only(text: str) -> bool:
    stripped = text.strip()
    return stripped in _ICON_CHARS


def _clean_run_text(text: str) -> str:
    stripped = text.strip()
    if re.fullmatch(r"Normal|Slow", stripped, re.IGNORECASE):
        return ""
    return text


def _apply_run_rules(run, *, min_text_pt: float) -> None:
    text = run.text
    if not text.strip():
        return
    if _is_icon_only(text):
        return
    if run.font.size is None:
        run.font.size = Pt(min_text_pt)
        return
    if run.font.size.pt < min_text_pt:
        run.font.size = Pt(min_text_pt)


def _paragraph_is_title(paragraph) -> bool:
    sizes = [run.font.size.pt for run in paragraph.runs if run.font.size is not None]
    return bool(sizes) and min(sizes) >= _TITLE_FONT_PT


def _body_paragraphs(text_frame):
    paragraphs = []
    for paragraph in text_frame.paragraphs:
        text = paragraph.text.strip()
        if not text or _is_marker_only_content(text):
            continue
        if _paragraph_is_title(paragraph):
            continue
        paragraphs.append(paragraph)
    return paragraphs


def _fit_text_frame_font(
    text_frame,
    *,
    audio_icons: int = 0,
    max_text_pt: float = _MAX_TEXT_FONT_PT,
) -> None:
    paragraphs = _body_paragraphs(text_frame)
    if not paragraphs:
        return

    lines = [paragraph.text.strip() for paragraph in paragraphs]
    line_count = len(lines)
    max_line_len = max(len(line) for line in lines)
    target = adaptive_font_pt(line_count, max_line_len, audio_icons=audio_icons)
    target = min(max_text_pt, target)

    for paragraph in paragraphs:
        for run in paragraph.runs:
            if _is_icon_only(run.text.strip()):
                run.font.size = Pt(14.0)
                continue
            if not run.text.strip():
                continue
            run.font.size = Pt(target)


def _fit_shape_fonts(shapes, *, audio_icons: int = 0) -> None:
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            _fit_shape_fonts(shape.shapes, audio_icons=audio_icons)
            continue
        if shape.has_table:
            for row in shape.table.rows:
                for cell in row.cells:
                    _fit_text_frame_font(cell.text_frame, audio_icons=audio_icons)
            continue
        if hasattr(shape, "text_frame"):
            _fit_text_frame_font(shape.text_frame, audio_icons=audio_icons)


def _apply_text_frame_rules(text_frame, *, min_text_pt: float) -> None:
    for paragraph in text_frame.paragraphs:
        for run in paragraph.runs:
            _apply_run_rules(run, min_text_pt=min_text_pt)


def _apply_shape_rules(shapes, *, min_text_pt: float) -> None:
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            _apply_shape_rules(shape.shapes, min_text_pt=min_text_pt)
            continue
        if shape.has_table:
            for row in shape.table.rows:
                for cell in row.cells:
                    _apply_text_frame_rules(cell.text_frame, min_text_pt=min_text_pt)
            continue
        if hasattr(shape, "text_frame"):
            _apply_text_frame_rules(shape.text_frame, min_text_pt=min_text_pt)


_AUDIO_MARKER_TEXT = "🔊 \xa0 🐢"


def _shape_is_marker_only(text: str) -> bool:
    stripped = text.strip()
    if re.fullmatch(r"Normal|Slow", stripped, re.IGNORECASE):
        return True
    if not stripped:
        return False
    return all(ch in _ICON_CHARS or ch.isspace() for ch in stripped)


def _shape_needs_marker_line(text: str) -> bool:
    stripped = text.strip()
    if not stripped or "🔊" in stripped or "🐢" in stripped:
        return False
    if stripped in {
        "Break Time",
        "Lesson Goals",
        "Core Structures",
        "Core Patterns",
        "High-Frequency Words",
    }:
        return False
    if re.search(r"\w\s*/\s*\w", stripped) and not re.search(r"[.!?]", stripped):
        return False
    if re.search(r"_{3,}", stripped):
        return False
    if stripped.startswith("LESSON ") or stripped.startswith("ESL FOUNDATION"):
        return False
    if re.fullmatch(r"\d+", stripped):
        return False
    if " " not in stripped and stripped.islower() and len(stripped) <= 3:
        return False
    latin = sum(ch.isascii() and ch.isalpha() for ch in stripped)
    return latin >= 2


def _write_marker_paragraph(paragraph) -> None:
    paragraph.clear()
    parts = ["🔊", " \xa0 ", "🐢"]
    for part in parts:
        run = paragraph.add_run()
        run.text = part
        run.font.size = Pt(14.0)


def _set_marker_shape_text(text_frame) -> None:
    _write_marker_paragraph(text_frame.paragraphs[0])


def _append_marker_line(text_frame) -> None:
    _write_marker_paragraph(text_frame.add_paragraph())


def _strip_shape_labels(shapes) -> None:
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            _strip_shape_labels(shape.shapes)
            continue
        if shape.has_table:
            for row in shape.table.rows:
                for cell in row.cells:
                    if re.fullmatch(r"Normal|Slow", cell.text.strip(), re.IGNORECASE):
                        cell.text_frame.text = ""
            continue
        if hasattr(shape, "text_frame"):
            if re.fullmatch(r"Normal|Slow", shape.text.strip(), re.IGNORECASE):
                shape.text_frame.text = ""


def strip_audio_marker_labels(
    path: str | Path,
    *,
    output_path: str | Path | None = None,
) -> Path:
    """Remove Normal/Slow labels from slide audio markers, keeping 🔊 and 🐢 icons."""
    source = Path(path)
    target = Path(output_path) if output_path else source
    presentation = Presentation(str(source))

    for slide in presentation.slides:
        _strip_shape_labels(slide.shapes)

    presentation.save(str(target))
    return target


def strip_lesson_audio_marker_labels(
    output_dir: str | Path,
    lesson_numbers: range | list[int] | None = None,
) -> list[Path]:
    output_dir = Path(output_dir)
    numbers = list(lesson_numbers) if lesson_numbers is not None else list(range(1, 11))
    updated: list[Path] = []

    for lesson_number in numbers:
        matches = [
            path
            for path in sorted(output_dir.glob("lesson_*_*.pptx"))
            if re.match(rf"lesson_{lesson_number}_", path.name, re.IGNORECASE)
        ]
        if not matches:
            matches = sorted(output_dir.glob(f"Lesson {lesson_number} *.pptx"))
        for path in matches:
            strip_audio_marker_labels(path)
            updated.append(path)

    return updated


def restore_audio_markers(
    path: str | Path,
    *,
    output_path: str | Path | None = None,
) -> Path:
    """Restore 🔊 / 🐢 audio marker icons on slides."""
    source = Path(path)
    target = Path(output_path) if output_path else source
    presentation = Presentation(str(source))
    last_index = len(presentation.slides) - 1

    for index, slide in enumerate(presentation.slides):
        if index == 0 or index == last_index:
            continue
        shapes = list(slide.shapes)
        slide_has_markers = any(
            hasattr(shape, "text_frame")
            and (
                _shape_is_marker_only(shape.text)
                or ("🔊" in shape.text and ("Normal" in shape.text or "Slow" in shape.text))
            )
            for shape in shapes
        )
        for shape in shapes:
            if not hasattr(shape, "text_frame"):
                continue
            text = shape.text.strip()
            if not text:
                continue
            if _shape_is_marker_only(text):
                _set_marker_shape_text(shape.text_frame)
                continue
            if not slide_has_markers and _shape_needs_marker_line(text):
                _append_marker_line(shape.text_frame)

    presentation.save(str(target))
    return target


def restore_lesson_audio_markers(
    output_dir: str | Path,
    lesson_numbers: range | list[int] | None = None,
) -> list[Path]:
    output_dir = Path(output_dir)
    numbers = list(lesson_numbers) if lesson_numbers is not None else list(range(1, 11))
    updated: list[Path] = []

    for lesson_number in numbers:
        matches = [
            path
            for path in sorted(output_dir.glob("lesson_*_*.pptx"))
            if re.match(rf"lesson_{lesson_number}_", path.name, re.IGNORECASE)
        ]
        if not matches:
            matches = sorted(output_dir.glob(f"Lesson {lesson_number} *.pptx"))
        for path in matches:
            restore_audio_markers(path)
            updated.append(path)

    return updated


def apply_slide_text_rules(
    path: str | Path,
    *,
    min_text_pt: float = _MIN_TEXT_FONT_PT,
    output_path: str | Path | None = None,
) -> Path:
    """Strip Normal/Slow labels, keep audio icons, and floor text at min_text_pt."""
    source = Path(path)
    target = Path(output_path) if output_path else source
    presentation = Presentation(str(source))

    for slide in presentation.slides:
        _apply_shape_rules(slide.shapes, min_text_pt=min_text_pt)

    presentation.save(str(target))
    return target


def apply_lesson_slide_text_rules(
    output_dir: str | Path,
    lesson_numbers: range | list[int] | None = None,
    *,
    min_text_pt: float = _MIN_TEXT_FONT_PT,
) -> list[Path]:
    output_dir = Path(output_dir)
    numbers = list(lesson_numbers) if lesson_numbers is not None else list(range(1, 11))
    updated: list[Path] = []

    for lesson_number in numbers:
        matches = [
            path
            for path in sorted(output_dir.glob("lesson_*_*.pptx"))
            if re.match(rf"lesson_{lesson_number}_", path.name, re.IGNORECASE)
        ]
        if not matches:
            matches = sorted(output_dir.glob(f"Lesson {lesson_number} *.pptx"))
        for path in matches:
            apply_slide_text_rules(path, min_text_pt=min_text_pt)
            updated.append(path)

    return updated


_MARKER_ICON_PT = 14.0


def _marker_suffix(text: str) -> str:
    icons: list[str] = []
    if "🔊" in text:
        icons.append("🔊")
    if "🐢" in text:
        icons.append("🐢")
    if not icons:
        return ""
    return " " + " ".join(icons)


def _is_marker_only_content(text: str) -> bool:
    return _shape_is_marker_only(text)


def _append_marker_run(paragraph, marker_text: str) -> None:
    suffix = _marker_suffix(marker_text)
    if not suffix:
        return
    run = paragraph.add_run()
    run.text = suffix
    run.font.size = Pt(_MARKER_ICON_PT)


def _remove_paragraph(paragraph) -> None:
    element = paragraph._element
    element.getparent().remove(element)


def _remove_shape(shape) -> None:
    element = shape._element
    element.getparent().remove(element)


def _inline_newline_markers_in_paragraph(paragraph) -> None:
    for run in list(paragraph.runs):
        if "\n" not in run.text:
            continue
        head, tail = run.text.split("\n", 1)
        tail_stripped = tail.strip()
        if not _is_marker_only_content(tail_stripped):
            continue
        run.text = head.rstrip()
        _append_marker_run(paragraph, tail_stripped)


def _inline_markers_in_text_frame(text_frame) -> None:
    for paragraph in text_frame.paragraphs:
        _inline_newline_markers_in_paragraph(paragraph)

    paragraphs = list(text_frame.paragraphs)
    index = 1
    while index < len(paragraphs):
        current = paragraphs[index]
        if not _is_marker_only_content(current.text):
            index += 1
            continue
        prev = paragraphs[index - 1]
        _append_marker_run(prev, current.text)
        _remove_paragraph(current)
        paragraphs.pop(index)


def _inline_markers_in_shapes(shapes) -> None:
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            _inline_markers_in_shapes(shape.shapes)
            continue
        if shape.has_table:
            for row in shape.table.rows:
                for cell in row.cells:
                    _inline_markers_in_text_frame(cell.text_frame)
            continue
        if hasattr(shape, "text_frame"):
            _inline_markers_in_text_frame(shape.text_frame)


def _merge_separate_marker_shapes(slide) -> None:
    text_shapes = [
        shape
        for shape in slide.shapes
        if hasattr(shape, "text_frame") and shape.text.strip()
    ]
    marker_shapes = [
        shape for shape in text_shapes if _shape_is_marker_only(shape.text.strip())
    ]
    if not marker_shapes:
        return

    sentence_shapes = [
        shape
        for shape in text_shapes
        if not _shape_is_marker_only(shape.text.strip())
    ]

    for marker in marker_shapes:
        candidates = [shape for shape in sentence_shapes if shape.top < marker.top]
        if not candidates:
            continue
        target = max(candidates, key=lambda shape: shape.top)
        paragraph = target.text_frame.paragraphs[-1]
        _append_marker_run(paragraph, marker.text)
        _remove_shape(marker)


def _enhance_content_slide(slide, *, min_text_pt: float) -> None:
    _strip_shape_labels(slide.shapes)
    _apply_shape_rules(slide.shapes, min_text_pt=min_text_pt)
    _inline_markers_in_shapes(slide.shapes)
    _merge_separate_marker_shapes(slide)
    audio_icons = sum(
        1 for shape in slide.shapes if getattr(shape, "media_type", None) is not None
    )
    _fit_shape_fonts(slide.shapes, audio_icons=audio_icons)


def fit_lesson_slide_text(
    path: str | Path,
    *,
    output_path: str | Path | None = None,
) -> Path:
    """Shrink dense middle-slide text so it stays inside the slide area."""
    source = Path(path)
    target = Path(output_path) if output_path else source
    presentation = Presentation(str(source))
    last_index = len(presentation.slides) - 1

    for index, slide in enumerate(presentation.slides):
        if index == 0 or index == last_index:
            continue
        audio_icons = sum(
            1 for shape in slide.shapes if getattr(shape, "media_type", None) is not None
        )
        _fit_shape_fonts(slide.shapes, audio_icons=audio_icons)

    presentation.save(str(target))
    return target


def fit_lesson_slide_text_batch(
    output_dir: str | Path,
    lesson_numbers: range | list[int] | None = None,
) -> list[Path]:
    output_dir = Path(output_dir)
    updated: list[Path] = []
    for path in _lesson_pptx_paths(output_dir, lesson_numbers):
        fit_lesson_slide_text(path)
        updated.append(path)
    return updated


def apply_lesson_font_floor(
    path: str | Path,
    *,
    min_text_pt: float = _MIN_TEXT_FONT_PT,
    output_path: str | Path | None = None,
) -> Path:
    """Floor text at min_text_pt on middle slides; cover and end page unchanged."""
    source = Path(path)
    target = Path(output_path) if output_path else source
    presentation = Presentation(str(source))
    last_index = len(presentation.slides) - 1

    for index, slide in enumerate(presentation.slides):
        if index == 0 or index == last_index:
            continue
        _apply_shape_rules(slide.shapes, min_text_pt=min_text_pt)

    presentation.save(str(target))
    return target


def apply_lesson_font_floor_batch(
    output_dir: str | Path,
    lesson_numbers: range | list[int] | None = None,
    *,
    min_text_pt: float = _MIN_TEXT_FONT_PT,
) -> list[Path]:
    output_dir = Path(output_dir)
    updated: list[Path] = []
    for path in _lesson_pptx_paths(output_dir, lesson_numbers):
        apply_lesson_font_floor(path, min_text_pt=min_text_pt)
        updated.append(path)
    return updated


def apply_lesson_slide_enhancements(
    path: str | Path,
    *,
    min_text_pt: float = _MIN_TEXT_FONT_PT,
    output_path: str | Path | None = None,
) -> Path:
    """Enhance middle lesson slides: floor fonts at min_text_pt and inline audio icons.

    Slide 0 (cover) and the last slide (end page) are left unchanged.
    Speaker notes are never modified.
    """
    source = Path(path)
    target = Path(output_path) if output_path else source
    presentation = Presentation(str(source))
    last_index = len(presentation.slides) - 1

    for index, slide in enumerate(presentation.slides):
        if index == 0 or index == last_index:
            continue
        _enhance_content_slide(slide, min_text_pt=min_text_pt)

    presentation.save(str(target))
    return target


def _strip_icon_markers_from_text(text: str) -> str:
    cleaned = re.sub(r"([^🔊🐢]+?)\s*🔊\s*🐢", r"\1", text)
    for icon in _ICON_CHARS:
        cleaned = cleaned.replace(icon, "")
    cleaned = re.sub(r"[ \t\xa0]+", " ", cleaned)
    cleaned = re.sub(r" *\n *", "\n", cleaned)
    return cleaned.strip()


def _strip_icons_from_text_frame(text_frame) -> None:
    for paragraph in list(text_frame.paragraphs):
        if _is_marker_only_content(paragraph.text):
            _remove_paragraph(paragraph)
            continue
        for run in paragraph.runs:
            if not run.text:
                continue
            if _is_marker_only_content(run.text):
                run.text = ""
                continue
            cleaned = _strip_icon_markers_from_text(run.text)
            if cleaned != run.text:
                run.text = cleaned

    paragraphs = list(text_frame.paragraphs)
    index = 1
    while index < len(paragraphs):
        if _is_marker_only_content(paragraphs[index].text):
            _remove_paragraph(paragraphs[index])
            paragraphs.pop(index)
            continue
        index += 1


def _strip_icons_from_shapes(shapes) -> None:
    for shape in list(shapes):
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            _strip_icons_from_shapes(shape.shapes)
            continue
        if getattr(shape, "media_type", None) is not None:
            _remove_shape(shape)
            continue
        if not hasattr(shape, "text_frame"):
            continue
        text = shape.text.strip()
        if not text:
            continue
        if _shape_is_marker_only(text):
            _remove_shape(shape)
            continue
        cleaned = _strip_icon_markers_from_text(shape.text)
        if cleaned != text:
            _strip_icons_from_text_frame(shape.text_frame)


def strip_cover_end_audio_markers(
    path: str | Path,
    *,
    output_path: str | Path | None = None,
) -> Path:
    """Remove 🔊 / 🐢 markers from the cover slide and end slide only."""
    source = Path(path)
    target = Path(output_path) if output_path else source
    presentation = Presentation(str(source))
    last_index = len(presentation.slides) - 1

    for index in (0, last_index):
        _strip_icons_from_shapes(presentation.slides[index].shapes)

    presentation.save(str(target))
    return target


def strip_cover_end_audio_markers_batch(
    output_dir: str | Path,
    lesson_numbers: range | list[int] | None = None,
) -> list[Path]:
    output_dir = Path(output_dir)
    updated: list[Path] = []
    for path in _lesson_pptx_paths(output_dir, lesson_numbers):
        strip_cover_end_audio_markers(path)
        updated.append(path)
    return updated


def _lesson_pptx_paths(
    output_dir: Path,
    lesson_numbers: range | list[int] | None = None,
) -> list[Path]:
    numbers = list(lesson_numbers) if lesson_numbers is not None else list(range(1, 11))
    paths: list[Path] = []
    seen: set[Path] = set()

    for lesson_number in numbers:
        matches = [
            path
            for path in sorted(output_dir.glob("lesson_*_*.pptx"))
            if re.match(rf"lesson_{lesson_number}_", path.name, re.IGNORECASE)
        ]
        if not matches:
            matches = sorted(output_dir.glob(f"Lesson {lesson_number} *.pptx"))
        for path in matches:
            resolved = path.resolve()
            if resolved not in seen:
                seen.add(resolved)
                paths.append(path)

    return paths


def apply_lesson_slide_enhancements_batch(
    output_dir: str | Path,
    lesson_numbers: range | list[int] | None = None,
    *,
    min_text_pt: float = _MIN_TEXT_FONT_PT,
) -> list[Path]:
    output_dir = Path(output_dir)
    updated: list[Path] = []

    for path in _lesson_pptx_paths(output_dir, lesson_numbers):
        apply_lesson_slide_enhancements(path, min_text_pt=min_text_pt)
        updated.append(path)

    return updated
