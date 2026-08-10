from __future__ import annotations

from pathlib import Path

import pytest

from manual_to_slides.parser.course_docx_parser import CourseDocxParser, is_course_docx
from manual_to_slides.parser import get_docx_parser


COURSE_DOCX = Path("data/input/Course1-10.docx")


@pytest.mark.skipif(not COURSE_DOCX.exists(), reason="Course1-10.docx not available")
def test_is_course_docx_detects_course_file():
    assert is_course_docx(COURSE_DOCX) is True


@pytest.mark.skipif(not COURSE_DOCX.exists(), reason="Course1-10.docx not available")
def test_course_parser_finds_all_ten_lessons():
    parser = CourseDocxParser(COURSE_DOCX)
    assert parser.lesson_numbers() == list(range(1, 11))


@pytest.mark.skipif(not COURSE_DOCX.exists(), reason="Course1-10.docx not available")
def test_course_parser_lesson_2_uses_course_tables_not_old_supplements():
    lesson = CourseDocxParser(COURSE_DOCX).parse_lesson(2)
    assert lesson.source_format == "course"
    assert "In the Room" in lesson.title
    assert "in / on / at" in lesson.theme.lower() or "in" in lesson.theme
    english = "\n".join(slide.student_text for slide in lesson.slides)
    assert "I go to the shop." in english
    assert "The pen is in the bag." in english


@pytest.mark.skipif(not COURSE_DOCX.exists(), reason="Course1-10.docx not available")
def test_course_parser_lesson_9_sentences():
    lesson = CourseDocxParser(COURSE_DOCX).parse_lesson(9)
    english = "\n".join(slide.student_text for slide in lesson.slides)
    assert "I will come tomorrow." in english
    assert "If you want, sit here." in english


@pytest.mark.skipif(not COURSE_DOCX.exists(), reason="Course1-10.docx not available")
def test_get_docx_parser_selects_course_parser():
    parser = get_docx_parser(COURSE_DOCX)
    assert isinstance(parser, CourseDocxParser)
