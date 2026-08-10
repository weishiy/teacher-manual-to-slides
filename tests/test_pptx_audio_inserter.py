from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from pptx import Presentation
from pptx.util import Inches, Pt

from manual_to_slides.generators.pptx_audio_inserter import (
    count_embedded_media,
    ensure_lesson_pptx,
    find_lesson_pptx,
    insert_pptx_audio,
)
from manual_to_slides.generators.sentence_audio import hash_slug, slugify_sentence


def _add_textbox(slide, text: str, *, top: float, left: float = 1.0, size_pt: float = 20.0):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(8), Inches(1))
    run = box.text_frame.paragraphs[0].add_run()
    run.text = text
    run.font.size = Pt(size_pt)
    return box


def _make_marked_deck(tmp_path: Path) -> Path:
    path = tmp_path / "lesson_1_test.pptx"
    presentation = Presentation()
    layout = presentation.slide_layouts[6]

    presentation.slides.add_slide(layout)
    middle = presentation.slides.add_slide(layout)
    _add_textbox(middle, "I am here. 🔊 🐢", top=1.0)
    _add_textbox(middle, "You are here. 🔊 🐢", top=2.0)
    presentation.slides.add_slide(layout)

    presentation.save(str(path))
    return path


def _write_fake_pair(audio_dir: Path, sentence: str) -> None:
    audio_dir.mkdir(parents=True, exist_ok=True)
    slug = hash_slug(sentence)
    (audio_dir / f"{slug}_normal.mp3").write_bytes(b"fake-normal")
    (audio_dir / f"{slug}_slow.mp3").write_bytes(b"fake-slow")


def _poster_path() -> Path:
    poster = Path("data/assets/speaker_icon.png")
    if not poster.exists():
        pytest.skip("speaker_icon.png not available")
    return poster


def test_insert_pptx_audio_embeds_normal_and_slow_icons(tmp_path: Path):
    source = _make_marked_deck(tmp_path)
    audio_dir = tmp_path / "audio" / "lesson_1"
    _write_fake_pair(audio_dir, "I am here.")
    _write_fake_pair(audio_dir, "You are here.")

    target, added = insert_pptx_audio(
        source,
        tmp_path / "audio",
        poster_path=_poster_path(),
        use_tts=False,
    )

    assert added == 4
    assert count_embedded_media(target) == 4


def test_insert_pptx_audio_skips_cover_and_end_slides(tmp_path: Path):
    source = _make_marked_deck(tmp_path)
    audio_dir = tmp_path / "audio" / "lesson_1"
    _write_fake_pair(audio_dir, "I am here.")
    _write_fake_pair(audio_dir, "You are here.")

    insert_pptx_audio(
        source,
        tmp_path / "audio",
        poster_path=_poster_path(),
        use_tts=False,
    )

    presentation = Presentation(str(source))
    for index in (0, len(presentation.slides) - 1):
        slide_media = sum(
            1
            for shape in presentation.slides[index].shapes
            if getattr(shape, "media_type", None) is not None
        )
        assert slide_media == 0


def test_insert_pptx_audio_skip_existing(tmp_path: Path):
    source = _make_marked_deck(tmp_path)
    audio_dir = tmp_path / "audio" / "lesson_1"
    _write_fake_pair(audio_dir, "I am here.")
    _write_fake_pair(audio_dir, "You are here.")

    insert_pptx_audio(
        source,
        tmp_path / "audio",
        poster_path=_poster_path(),
        use_tts=False,
    )
    _, added_second_pass = insert_pptx_audio(
        source,
        tmp_path / "audio",
        poster_path=_poster_path(),
        use_tts=False,
        skip_existing=True,
    )

    assert added_second_pass == 0
    assert count_embedded_media(source) == 4


def test_insert_pptx_audio_requires_files_when_no_tts(tmp_path: Path):
    source = _make_marked_deck(tmp_path)

    target, added = insert_pptx_audio(
        source,
        tmp_path / "audio",
        poster_path=_poster_path(),
        use_tts=False,
    )

    assert added == 0
    assert count_embedded_media(target) == 0


def test_find_lesson_pptx_matches_lesson_prefix(tmp_path: Path):
    deck = tmp_path / "lesson_3_He-Is-She-Is.pptx"
    deck.write_bytes(b"pptx")

    assert find_lesson_pptx(tmp_path, 3) == deck


def test_insert_pptx_audio_unmarked_practice_sentences(tmp_path: Path):
    path = tmp_path / "lesson_1_unmarked.pptx"
    presentation = Presentation()
    layout = presentation.slide_layouts[6]
    presentation.slides.add_slide(layout)
    middle = presentation.slides.add_slide(layout)
    _add_textbox(middle, "I am here.", top=1.0)
    _add_textbox(middle, "You are here.", top=2.0)
    presentation.slides.add_slide(layout)
    presentation.save(str(path))

    audio_dir = tmp_path / "audio" / "Lesson 1"
    audio_dir.mkdir(parents=True)
    (audio_dir / "I am here.mp3").write_bytes(b"mp3")
    (audio_dir / "You are here.mp3").write_bytes(b"mp3")

    _, added = insert_pptx_audio(
        path,
        tmp_path / "audio",
        poster_path=_poster_path(),
        use_tts=False,
    )

    assert added == 4
    assert count_embedded_media(path) == 4


def test_insert_pptx_audio_multiline_shape_gets_all_rows(tmp_path: Path):
    path = tmp_path / "lesson_1_dense.pptx"
    presentation = Presentation()
    layout = presentation.slide_layouts[6]
    presentation.slides.add_slide(layout)
    middle = presentation.slides.add_slide(layout)
    _add_textbox(middle, "I am here.", top=1.0)
    lines = [
        "We are in the room.",
        "The cup is on the table.",
        "He has a phone.",
        "She was at home yesterday.",
        "I will come tomorrow.",
        "Tea or water?",
        "If you want, sit here.",
        "We talk about family.",
    ]
    _add_textbox(middle, "\n".join(lines), top=2.0, size_pt=18.0)
    presentation.slides.add_slide(layout)
    presentation.save(str(path))

    audio_dir = tmp_path / "audio" / "lesson_1"
    for line in ["I am here.", *lines]:
        _write_fake_pair(audio_dir, line)

    _, added = insert_pptx_audio(
        path,
        tmp_path / "audio",
        poster_path=_poster_path(),
        use_tts=False,
    )

    assert added == 18
    assert count_embedded_media(path) == 18

    _, added_second = insert_pptx_audio(
        path,
        tmp_path / "audio",
        poster_path=_poster_path(),
        use_tts=False,
        skip_existing=True,
    )
    assert added_second == 0


def test_insert_pptx_audio_repairs_mismatched_sentence_audio(tmp_path: Path):
    from manual_to_slides.generators.pptx_audio_inserter import _mp3_matches_sentence

    assert not _mp3_matches_sentence(
        "but_clear_fd6c59a62fbe_normal.mp3", "Slow but clear."
    )
    assert _mp3_matches_sentence(
        "slow_but_clear_9d3e8a4d9188_normal.mp3", "Slow but clear."
    )


def test_ensure_lesson_pptx_copies_from_cache(tmp_path: Path):
    cache_dir = tmp_path / "_original_cache"
    cache_dir.mkdir()
    cache_file = cache_dir / "lesson_7_sample.pptx"
    shutil.copy2(_make_marked_deck(tmp_path), cache_file)

    prepared = ensure_lesson_pptx(tmp_path, 7)
    assert prepared is not None
    assert prepared.exists()
    assert prepared.name == "lesson_7_sample.pptx"


def test_media_insertion_blocked_probes_when_counts_match(tmp_path: Path, monkeypatch):
    from manual_to_slides.generators.pptx_audio_inserter import _media_insertion_blocked

    pptx = _make_marked_deck(tmp_path)
    mp3 = tmp_path / "probe.mp3"
    mp3.write_bytes(b"mp3")
    poster = _poster_path()

    monkeypatch.setattr(
        "manual_to_slides.generators.pptx_audio_inserter._count_zip_mp3",
        lambda _path: 4,
    )
    monkeypatch.setattr(
        "manual_to_slides.generators.pptx_audio_inserter.count_embedded_media",
        lambda _path: 4,
    )
    probed = {"called": False}

    def fake_probe(_path, _mp3, _poster):
        probed["called"] = True
        return True

    monkeypatch.setattr(
        "manual_to_slides.generators.pptx_audio_inserter._probe_media_insert",
        fake_probe,
    )

    assert _media_insertion_blocked(pptx, mp3_path=mp3, poster=poster) is False
    assert not probed["called"]


def test_media_insertion_blocked_detects_mismatched_counts(tmp_path: Path, monkeypatch):
    from manual_to_slides.generators.pptx_audio_inserter import _media_insertion_blocked

    pptx = _make_marked_deck(tmp_path)
    mp3 = tmp_path / "probe.mp3"
    mp3.write_bytes(b"mp3")
    poster = _poster_path()

    monkeypatch.setattr(
        "manual_to_slides.generators.pptx_audio_inserter._count_zip_mp3",
        lambda _path: 98,
    )
    monkeypatch.setattr(
        "manual_to_slides.generators.pptx_audio_inserter.count_embedded_media",
        lambda _path: 128,
    )
    monkeypatch.setattr(
        "manual_to_slides.generators.pptx_audio_inserter._probe_media_insert",
        lambda *_args, **_kwargs: True,
    )

    assert _media_insertion_blocked(pptx, mp3_path=mp3, poster=poster) is True


def test_shape_audio_count_ignores_lower_shape_icons(tmp_path: Path):
    from manual_to_slides.generators.pptx_audio_inserter import (
        _add_audio_icon,
        _shape_audio_count,
    )

    path = tmp_path / "stacked.pptx"
    presentation = Presentation()
    layout = presentation.slide_layouts[6]
    slide = presentation.slides.add_slide(layout)
    top_box = _add_textbox(slide, "I am here.\nYou are here.\nWe are here.", top=1.0)
    lower_box = _add_textbox(slide, "He is here.\nShe is here.", top=2.6)
    presentation.save(str(path))

    poster = _poster_path()
    mp3 = tmp_path / "clip.mp3"
    mp3.write_bytes(b"mp3")
    base_left = top_box.left + top_box.width - (Inches(0.35) * 2 + Inches(0.05))
    _add_audio_icon(
        slide,
        mp3,
        left=base_left,
        top=top_box.top,
        poster=poster,
    )
    _add_audio_icon(
        slide,
        mp3,
        left=base_left + Inches(0.35) + Inches(0.05),
        top=top_box.top,
        poster=poster,
    )
    lower_left = lower_box.left + lower_box.width - (Inches(0.35) * 2 + Inches(0.05))
    _add_audio_icon(
        slide,
        mp3,
        left=lower_left,
        top=lower_box.top,
        poster=poster,
    )
    _add_audio_icon(
        slide,
        mp3,
        left=lower_left + Inches(0.35) + Inches(0.05),
        top=lower_box.top,
        poster=poster,
    )

    assert _shape_audio_count(slide, top_box) == 2
    assert _shape_audio_count(slide, lower_box) == 2


def test_purge_orphan_media_rels_removes_missing_targets(tmp_path: Path):
    import io
    import zipfile
    from xml.etree import ElementTree as ET

    from manual_to_slides.generators.pptx_audio_inserter import (
        _purge_orphan_media_rels,
    )

    path = tmp_path / "broken.pptx"
    rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://example" Target="../media/missing.mp3"/>
  <Relationship Id="rId2" Type="http://example" Target="../slides/slide1.xml"/>
</Relationships>"""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zout:
        zout.writestr("ppt/slides/_rels/slide1.xml.rels", rels)
        zout.writestr("ppt/slides/slide1.xml", "<slide/>")
    path.write_bytes(buffer.getvalue())

    _purge_orphan_media_rels(path)
    with zipfile.ZipFile(path) as archive:
        cleaned = archive.read("ppt/slides/_rels/slide1.xml.rels").decode("utf-8")
    assert "missing.mp3" not in cleaned
    assert "slide1.xml" in cleaned


def test_repair_does_not_remove_stacked_column_icons(tmp_path: Path):
    from manual_to_slides.generators.pptx_audio_inserter import (
        _insert_shape_audio,
        _is_audio_icon,
        _repair_mismatched_shape_audio,
    )
    from manual_to_slides.generators.sentence_audio import (
        default_tts_voice,
        hash_slug,
    )

    path = tmp_path / "stacked-repair.pptx"
    presentation = Presentation()
    layout = presentation.slide_layouts[6]
    slide = presentation.slides.add_slide(layout)
    top_box = _add_textbox(slide, "I am here.\nYou are here.\nWe are here.", top=1.0)
    lower_box = _add_textbox(slide, "He is here.\nShe is here.", top=2.2)
    presentation.save(str(path))

    poster = _poster_path()
    mp3 = tmp_path / "clip.mp3"
    mp3.write_bytes(b"mp3")

    lesson_dir = tmp_path / "Lesson 1"
    lesson_dir.mkdir()
    for sentence in ("I am here.", "You are here.", "We are here.", "He is here.", "She is here."):
        slug = hash_slug(sentence)
        (lesson_dir / f"{slug}_normal.mp3").write_bytes(b"n")
        (lesson_dir / f"{slug}_slow.mp3").write_bytes(b"s")

    _insert_shape_audio(
        slide,
        top_box,
        ["I am here.", "You are here.", "We are here."],
        lesson_dir=lesson_dir,
        slow_cache_dir=tmp_path / "_slow_cache",
        voice=default_tts_voice(),
        slow_rate="-25%",
        slow_playback_rate=0.75,
        normal_poster=poster,
        slow_poster=poster,
        use_tts=False,
        missing=[],
        strip_markers=False,
        start_row=0,
    )
    assert any(
        "we_are" in shape.name
        for shape in slide.shapes
        if _is_audio_icon(shape)
    )

    _repair_mismatched_shape_audio(slide, lower_box, ["He is here.", "She is here."])
    assert any(
        "we_are" in shape.name
        for shape in slide.shapes
        if _is_audio_icon(shape)
    )
