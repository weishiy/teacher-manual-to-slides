from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from pptx import Presentation

from manual_to_slides.generators.speaker_notes_inserter import insert_speaker_notes
from manual_to_slides.parser.course_txt_parser import CourseTxtParser, parse_slide_block


COURSE_TXT = Path("data/input/Course1-10.txt")
LESSON1_PPTX = Path("data/output/gamma/lesson_1_Hello-I-Am-Here.pptx")


def test_parse_slide_block_splits_display_and_notes():
    block = (
        "I am here. [Do not display the bracketed slide label or instructions.]\n\n"
        "NOTES:\n"
        "⏰ 0–5分钟 安全开场\n"
        "老师（中文，温和）：“今天我们学英语。”"
    )
    body, notes = parse_slide_block(block)
    assert body == "I am here."
    assert "0–5分钟" in notes
    assert "今天我们学英语" in notes


def test_parse_slide_block_without_do_not_display_marker():
    block = (
        "I am at the door. This is a cup.\n\n"
        "NOTES:\n"
        "马上英语操练。"
    )
    body, notes = parse_slide_block(block)
    assert "I am at the door" in body
    assert notes == "马上英语操练。"


@pytest.mark.skipif(not COURSE_TXT.exists(), reason="Course1-10.txt not available")
def test_course_txt_parser_reads_notes_for_lesson_1_slide_3():
    lesson = CourseTxtParser(COURSE_TXT).parse_lesson(1)
    slide = lesson.slides[2]
    assert "0–5分钟" in slide.teacher_notes
    assert "I am here." in slide.student_text


@pytest.mark.skipif(not COURSE_TXT.exists(), reason="Course1-10.txt not available")
def test_course_txt_cover_slide_has_no_notes():
    lesson = CourseTxtParser(COURSE_TXT).parse_lesson(1)
    assert lesson.slides[0].teacher_notes.strip() == ""


@pytest.mark.skipif(
    not COURSE_TXT.exists() or not LESSON1_PPTX.exists(),
    reason="Course1-10.txt or lesson 1 PPTX not available",
)
def test_insert_speaker_notes_writes_to_notes_frame(tmp_path):
    source = tmp_path / "lesson_1_test.pptx"
    shutil.copy2(LESSON1_PPTX, source)
    report = insert_speaker_notes(COURSE_TXT, source)

    presentation = Presentation(str(source))
    warmup_notes = presentation.slides[2].notes_slide.notes_text_frame.text
    cover_notes_before = Presentation(str(LESSON1_PPTX)).slides[0].notes_slide.notes_text_frame.text
    cover_notes = presentation.slides[0].notes_slide.notes_text_frame.text

    assert report.slides_updated >= 12
    assert "0–5分钟" in warmup_notes
    assert cover_notes == cover_notes_before
    assert 1 in report.slides_without_notes
    assert report.count_mismatch is False
