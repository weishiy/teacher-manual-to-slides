from __future__ import annotations

from pathlib import Path

import pytest
from pptx import Presentation
from pptx.util import Inches, Pt

from manual_to_slides.generators.pptx_slide_text import (
    _shape_is_marker_only,
    apply_lesson_slide_enhancements,
)


def _add_textbox(slide, text: str, *, top: float, left: float = 1.0, size_pt: float = 20.0):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(8), Inches(1))
    run = box.text_frame.paragraphs[0].add_run()
    run.text = text
    run.font.size = Pt(size_pt)
    return box


def _make_three_slide_deck(tmp_path: Path) -> Path:
    path = tmp_path / "sample.pptx"
    presentation = Presentation()
    layout = presentation.slide_layouts[6]

    cover = presentation.slides.add_slide(layout)
    _add_textbox(cover, "LESSON 1", top=1.0, size_pt=16.0)

    middle = presentation.slides.add_slide(layout)
    _add_textbox(middle, "I am here.", top=1.0, size_pt=20.0)
    _add_textbox(middle, "🔊🐢", top=2.0, size_pt=14.0)

    end = presentation.slides.add_slide(layout)
    _add_textbox(end, "LESSON 1 COMPLETE", top=1.0, size_pt=16.0)

    presentation.save(str(path))
    return path


def test_shape_needs_marker_line_excludes_non_practice_content():
    from manual_to_slides.generators.pptx_slide_text import _shape_needs_marker_line

    assert _shape_needs_marker_line("I am here.")
    assert not _shape_needs_marker_line("Core Patterns")
    assert not _shape_needs_marker_line("the / a / in / on / at / to")
    assert _shape_needs_marker_line("Tea / Water please.")
    assert _shape_needs_marker_line(
        "This is a table.\nTea / Water please."
    )
    assert not _shape_needs_marker_line("I am ___.")
    assert not _shape_needs_marker_line("Lesson Goals")


def test_apply_lesson_slide_enhancements_scales_middle_slide(tmp_path: Path):
    source = _make_three_slide_deck(tmp_path)
    target = tmp_path / "enhanced.pptx"
    apply_lesson_slide_enhancements(source, output_path=target)

    presentation = Presentation(str(target))
    middle = presentation.slides[1]
    text_shapes = [shape for shape in middle.shapes if shape.has_text_frame and shape.text.strip()]
    assert len(text_shapes) == 1
    assert "🔊" in text_shapes[0].text
    assert "🐢" in text_shapes[0].text
    assert "\n" not in text_shapes[0].text
    run_sizes = [
        run.font.size.pt
        for paragraph in text_shapes[0].text_frame.paragraphs
        for run in paragraph.runs
        if run.text.strip() and run.font.size is not None
    ]
    assert run_sizes[0] == 25.0


def test_apply_lesson_slide_enhancements_leaves_cover_and_end_unchanged(tmp_path: Path):
    source = _make_three_slide_deck(tmp_path)
    before = Presentation(str(source))
    cover_before = before.slides[0].shapes[-1].text
    end_before = before.slides[2].shapes[-1].text

    apply_lesson_slide_enhancements(source)
    after = Presentation(str(source))
    assert after.slides[0].shapes[-1].text == cover_before
    assert after.slides[2].shapes[-1].text == end_before


def test_shape_is_marker_only_distinguishes_sentences_with_icons():
    assert _shape_is_marker_only("🔊 🐢")
    assert _shape_is_marker_only("🔊🐢")
    assert not _shape_is_marker_only("I am ___ 🔊 🐢")
    assert not _shape_is_marker_only("I am ___. 🔊 🐢")


def test_apply_lesson_slide_enhancements_preserves_number_and_sentence_shapes(tmp_path: Path):
    path = tmp_path / "goals.pptx"
    presentation = Presentation()
    layout = presentation.slide_layouts[6]
    presentation.slides.add_slide(layout)
    middle = presentation.slides.add_slide(layout)
    presentation.slides.add_slide(layout)

    number = middle.shapes.add_textbox(Inches(1), Inches(1), Inches(1), Inches(0.5))
    number.text_frame.paragraphs[0].add_run().text = "1"

    sentence = middle.shapes.add_textbox(Inches(1), Inches(2), Inches(4), Inches(1))
    run = sentence.text_frame.paragraphs[0].add_run()
    run.text = "I am ___ 🔊 🐢"
    run.font.size = Pt(20.0)

    presentation.save(str(path))
    apply_lesson_slide_enhancements(path)

    updated = Presentation(str(path)).slides[1]
    texts = sorted(
        shape.text.strip()
        for shape in updated.shapes
        if shape.has_text_frame and shape.text.strip()
    )
    assert "1" in texts
    assert any("I am ___" in text for text in texts)


def test_strip_cover_end_audio_markers(tmp_path: Path):
    from manual_to_slides.generators.pptx_slide_text import strip_cover_end_audio_markers

    path = tmp_path / "cover_end.pptx"
    presentation = Presentation()
    layout = presentation.slide_layouts[6]
    cover = presentation.slides.add_slide(layout)
    cover.shapes.add_textbox(Inches(1), Inches(1), Inches(8), Inches(1)).text = (
        "Hello.\n🔊 🐢"
    )
    presentation.slides.add_slide(layout)
    end = presentation.slides.add_slide(layout)
    end.shapes.add_textbox(Inches(1), Inches(1), Inches(8), Inches(1)).text = (
        "Goodbye.\n🔊 🐢"
    )
    presentation.save(str(path))

    strip_cover_end_audio_markers(path)
    updated = Presentation(str(path))
    assert "🔊" not in updated.slides[0].shapes[0].text
    assert "🔊" not in updated.slides[2].shapes[0].text
    assert updated.slides[2].shapes[0].text == "Goodbye."


def test_apply_lesson_slide_enhancements_inlines_paragraph_markers(tmp_path: Path):
    path = tmp_path / "inline.pptx"
    presentation = Presentation()
    layout = presentation.slide_layouts[6]
    presentation.slides.add_slide(layout)
    middle = presentation.slides.add_slide(layout)
    presentation.slides.add_slide(layout)

    box = middle.shapes.add_textbox(Inches(1), Inches(1), Inches(8), Inches(2))
    box.text_frame.paragraphs[0].add_run().text = "You are here."
    icon_para = box.text_frame.add_paragraph()
    icon_para.add_run().text = "🔊🐢"
    presentation.save(str(path))

    apply_lesson_slide_enhancements(path)
    updated = Presentation(str(path)).slides[1].shapes[0]
    assert updated.text == "You are here. 🔊 🐢"
    assert len(updated.text_frame.paragraphs) == 1


def test_apply_lesson_slide_enhancements_keeps_slow_but_clear_phrase(tmp_path: Path):
    from manual_to_slides.generators.pptx_slide_text import apply_lesson_slide_enhancements

    path = tmp_path / "slow_vocab.pptx"
    presentation = Presentation()
    layout = presentation.slide_layouts[6]
    presentation.slides.add_slide(layout)
    middle = presentation.slides.add_slide(layout)
    presentation.slides.add_slide(layout)

    box = middle.shapes.add_textbox(Inches(1), Inches(1), Inches(8), Inches(2))
    paragraph = box.text_frame.paragraphs[0]
    paragraph.add_run().text = "Slow "
    paragraph.add_run().text = "but clear."
    presentation.save(str(path))

    apply_lesson_slide_enhancements(path)
    updated = Presentation(str(path)).slides[1].shapes[0]
    assert "Slow but clear." in updated.text


def test_adaptive_font_pt_scales_with_line_count():
    from manual_to_slides.generators.pptx_slide_text import adaptive_font_pt

    assert adaptive_font_pt(3, 20) == 25.0
    assert adaptive_font_pt(6, 30) == 21.0
    assert adaptive_font_pt(9, 40) == 18.0
    assert adaptive_font_pt(12, 50) == 18.0


def test_fit_lesson_slide_text_shrinks_dense_slide(tmp_path: Path):
    from manual_to_slides.generators.pptx_slide_text import fit_lesson_slide_text

    path = tmp_path / "dense.pptx"
    presentation = Presentation()
    layout = presentation.slide_layouts[6]
    presentation.slides.add_slide(layout)
    middle = presentation.slides.add_slide(layout)
    presentation.slides.add_slide(layout)

    box = middle.shapes.add_textbox(Inches(1), Inches(1), Inches(8), Inches(5))
    tf = box.text_frame
    lines = [
        "Line one.",
        "Line two.",
        "Line three.",
        "Line four.",
        "Line five.",
        "Line six.",
        "Line seven.",
    ]
    for index, line in enumerate(lines):
        paragraph = tf.paragraphs[0] if index == 0 else tf.add_paragraph()
        run = paragraph.add_run()
        run.text = line
        run.font.size = Pt(28.0)
    presentation.save(str(path))

    fit_lesson_slide_text(path)
    updated = Presentation(str(path)).slides[1].shapes[0]
    sizes = [
        run.font.size.pt
        for paragraph in updated.text_frame.paragraphs
        for run in paragraph.runs
        if run.font.size is not None
    ]
    assert sizes
    assert max(sizes) <= 20.0
