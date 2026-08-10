from __future__ import annotations

from pathlib import Path

import pytest

from manual_to_slides.parser import get_docx_parser
from manual_to_slides.parser.course_txt_parser import CourseTxtParser, is_course_txt, parse_slide_block, split_display_lines
from manual_to_slides.integrations.gamma_card_layouts import build_lesson_cards


COURSE_TXT = Path("data/input/Course1-10.txt")


@pytest.mark.skipif(not COURSE_TXT.exists(), reason="Course1-10.txt not available")
def test_is_course_txt():
    assert is_course_txt(COURSE_TXT) is True


@pytest.mark.skipif(not COURSE_TXT.exists(), reason="Course1-10.txt not available")
def test_course_txt_parser_lesson_1_slide_2_has_goal_notes():
    lesson = CourseTxtParser(COURSE_TXT).parse_lesson(1)
    notes = lesson.slides[1].teacher_notes
    assert "可以直接拿进教室" in notes
    assert "I am / You are" in notes


@pytest.mark.skipif(not COURSE_TXT.exists(), reason="Course1-10.txt not available")
def test_course_txt_parser_finds_ten_lessons_with_expected_slide_counts():
    parser = CourseTxtParser(COURSE_TXT)
    assert parser.lesson_numbers() == list(range(1, 11))
    lesson = parser.parse_lesson(2)
    assert lesson.source_format == "course_txt"
    assert len(lesson.slide_lines) == 15
    assert "In the Room" in lesson.title
    assert len(parser.parse_lesson(1).slide_lines) == 14


@pytest.mark.skipif(not COURSE_TXT.exists(), reason="Course1-10.txt not available")
def test_course_txt_lesson_2_slide_9_has_shop_sentence():
    lesson = CourseTxtParser(COURSE_TXT).parse_lesson(2)
    slide_9 = lesson.slide_lines[8]
    assert any("I go to the shop." in line for line in slide_9)


@pytest.mark.skipif(not COURSE_TXT.exists(), reason="Course1-10.txt not available")
def test_build_course_txt_cards_has_fourteen_cards():
    lesson = CourseTxtParser(COURSE_TXT).parse_lesson(1)
    cards = build_lesson_cards(lesson)
    assert cards is not None
    assert len(cards) == 14
    assert "I am here." in cards[2]


def test_split_display_lines_hf_words():
    lines = split_display_lines(
        "Core Structures I am_ You are _ This is_ It is not_ High-Frequency Words the a in on at to of"
    )
    assert lines[-1] == "the / a / in / on / at / to / of"


def test_parse_slide_block_strips_unbracketed_do_not_display():
    body, notes = parse_slide_block(
        "Tea/Water please. Do not display the bracketed slide label or instructions.]\n\nNOTES:\nTeacher speaks."
    )
    assert body == "Tea/Water please."
    assert notes == "Teacher speaks."


@pytest.mark.skipif(not COURSE_TXT.exists(), reason="Course1-10.txt not available")
def test_course_txt_lesson_10_slide_10_has_question_list():
    lesson = CourseTxtParser(COURSE_TXT).parse_lesson(10)
    slide_10 = lesson.slide_lines[9]
    assert slide_10[0] == "What is this?"
    assert slide_10[-1] == "Which one do you want?"
    assert not any("At the Shop" in line for line in slide_10)


@pytest.mark.skipif(not COURSE_TXT.exists(), reason="Course1-10.txt not available")
def test_get_docx_parser_selects_txt_parser():
    parser = get_docx_parser(COURSE_TXT)
    assert isinstance(parser, CourseTxtParser)
