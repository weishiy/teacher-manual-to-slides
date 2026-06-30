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


def test_ensure_lesson_pptx_copies_from_cache(tmp_path: Path):
    cache_dir = tmp_path / "_original_cache"
    cache_dir.mkdir()
    cache_file = cache_dir / "lesson_7_sample.pptx"
    shutil.copy2(_make_marked_deck(tmp_path), cache_file)

    prepared = ensure_lesson_pptx(tmp_path, 7)
    assert prepared is not None
    assert prepared.exists()
    assert prepared.name == "lesson_7_sample.pptx"
