from __future__ import annotations

import re
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.util import Pt


def _scaled_pt(size_pt: float, factor: float) -> Pt:
    new_size = max(12.0, round(size_pt * factor * 2) / 2)
    return Pt(new_size)


TITLE_MIN_PT = 40.0
BODY_MIN_PT = 16.0
BODY_SCALE_FACTOR = 1.35
_SKIP_BOLD_TEXT = frozenset({"Normal", "Slow", "🔊", "🐢"})


def _is_skippable_run(text: str) -> bool:
    stripped = text.strip()
    if not stripped:
        return True
    if stripped in _SKIP_BOLD_TEXT:
        return True
    if len(stripped) <= 2 and not stripped.replace(":", "").isalpha():
        return True
    return False


def _enhance_text_frame(text_frame, *, title_min_pt: float, body_scale: float) -> None:
    for paragraph in text_frame.paragraphs:
        for run in paragraph.runs:
            if run.font.size is None:
                continue
            pt = run.font.size.pt
            if pt >= title_min_pt:
                continue
            if _is_skippable_run(run.text):
                continue
            new_pt = max(BODY_MIN_PT, round(pt * body_scale * 2) / 2)
            run.font.size = Pt(new_pt)
            run.font.bold = True


def _enhance_shapes(shapes, *, title_min_pt: float, body_scale: float) -> None:
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            _enhance_shapes(shape.shapes, title_min_pt=title_min_pt, body_scale=body_scale)
            continue
        if shape.has_table:
            for row in shape.table.rows:
                for cell in row.cells:
                    _enhance_text_frame(
                        cell.text_frame,
                        title_min_pt=title_min_pt,
                        body_scale=body_scale,
                    )
            continue
        if hasattr(shape, "text_frame"):
            _enhance_text_frame(
                shape.text_frame,
                title_min_pt=title_min_pt,
                body_scale=body_scale,
            )


def enhance_body_fonts(
    path: str | Path,
    *,
    title_min_pt: float = TITLE_MIN_PT,
    body_scale: float = BODY_SCALE_FACTOR,
    output_path: str | Path | None = None,
) -> Path:
    """Enlarge and bold body text while leaving large title fonts unchanged."""
    source = Path(path)
    target = Path(output_path) if output_path else source
    presentation = Presentation(str(source))

    for slide in presentation.slides:
        _enhance_shapes(
            slide.shapes,
            title_min_pt=title_min_pt,
            body_scale=body_scale,
        )

    presentation.save(str(target))
    return target


def enhance_lesson_body_fonts(
    output_dir: str | Path,
    lesson_numbers: range | list[int] | None = None,
    *,
    title_min_pt: float = TITLE_MIN_PT,
    body_scale: float = BODY_SCALE_FACTOR,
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
            enhance_body_fonts(
                path,
                title_min_pt=title_min_pt,
                body_scale=body_scale,
            )
            updated.append(path)

    return updated


UNIFORM_SCALE_FACTOR = 1.25


def _revert_text_frame(
    text_frame,
    *,
    title_min_pt: float,
    uniform_scale: float,
    body_scale: float,
) -> None:
    combined_body = uniform_scale * body_scale
    for paragraph in text_frame.paragraphs:
        for run in paragraph.runs:
            if run.font.size is None:
                continue
            pt = run.font.size.pt
            if pt >= title_min_pt:
                new_pt = round(pt / uniform_scale * 2) / 2
            elif _is_skippable_run(run.text):
                new_pt = round(pt / uniform_scale * 2) / 2
            else:
                new_pt = round(pt / combined_body * 2) / 2
                run.font.bold = False
            run.font.size = Pt(new_pt)


def _revert_shapes(
    shapes,
    *,
    title_min_pt: float,
    uniform_scale: float,
    body_scale: float,
) -> None:
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            _revert_shapes(
                shape.shapes,
                title_min_pt=title_min_pt,
                uniform_scale=uniform_scale,
                body_scale=body_scale,
            )
            continue
        if shape.has_table:
            for row in shape.table.rows:
                for cell in row.cells:
                    _revert_text_frame(
                        cell.text_frame,
                        title_min_pt=title_min_pt,
                        uniform_scale=uniform_scale,
                        body_scale=body_scale,
                    )
            continue
        if hasattr(shape, "text_frame"):
            _revert_text_frame(
                shape.text_frame,
                title_min_pt=title_min_pt,
                uniform_scale=uniform_scale,
                body_scale=body_scale,
            )


def revert_font_scaling(
    path: str | Path,
    *,
    title_min_pt: float = TITLE_MIN_PT,
    uniform_scale: float = UNIFORM_SCALE_FACTOR,
    body_scale: float = BODY_SCALE_FACTOR,
    output_path: str | Path | None = None,
) -> Path:
    """Undo uniform scaling and body-font enhancement."""
    source = Path(path)
    target = Path(output_path) if output_path else source
    presentation = Presentation(str(source))

    for slide in presentation.slides:
        _revert_shapes(
            slide.shapes,
            title_min_pt=title_min_pt,
            uniform_scale=uniform_scale,
            body_scale=body_scale,
        )

    presentation.save(str(target))
    return target


def revert_lesson_font_scaling(
    output_dir: str | Path,
    lesson_numbers: range | list[int] | None = None,
    *,
    title_min_pt: float = TITLE_MIN_PT,
    uniform_scale: float = UNIFORM_SCALE_FACTOR,
    body_scale: float = BODY_SCALE_FACTOR,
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
            revert_font_scaling(
                path,
                title_min_pt=title_min_pt,
                uniform_scale=uniform_scale,
                body_scale=body_scale,
            )
            updated.append(path)

    return updated


def _scale_text_frame(text_frame, factor: float) -> None:
    for paragraph in text_frame.paragraphs:
        for run in paragraph.runs:
            if run.font.size is not None:
                run.font.size = _scaled_pt(run.font.size.pt, factor)


def _scale_shapes(shapes, factor: float) -> None:
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            _scale_shapes(shape.shapes, factor)
            continue
        if shape.has_table:
            for row in shape.table.rows:
                for cell in row.cells:
                    _scale_text_frame(cell.text_frame, factor)
            continue
        if hasattr(shape, "text_frame"):
            _scale_text_frame(shape.text_frame, factor)


def scale_pptx_fonts(
    path: str | Path,
    *,
    factor: float = 1.25,
    output_path: str | Path | None = None,
) -> Path:
    """Increase all explicit font sizes on slides by the given factor."""
    source = Path(path)
    target = Path(output_path) if output_path else source
    presentation = Presentation(str(source))

    for slide in presentation.slides:
        _scale_shapes(slide.shapes, factor)

    presentation.save(str(target))
    return target


def scale_lesson_pptx_fonts(
    output_dir: str | Path,
    lesson_numbers: range | list[int] | None = None,
    *,
    factor: float = 1.25,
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
            scale_pptx_fonts(path, factor=factor)
            updated.append(path)

    return updated
