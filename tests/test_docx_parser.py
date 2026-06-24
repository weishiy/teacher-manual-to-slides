from pathlib import Path

import pytest

from manual_to_slides.parser.docx_parser import DocxParser
from manual_to_slides.samples import write_sample_manual


@pytest.fixture(scope="module")
def sample_manual(tmp_path_factory) -> Path:
    path = tmp_path_factory.mktemp("manuals") / "sample_manual.docx"
    write_sample_manual(path)
    return path


def test_parse_lesson_1(sample_manual: Path):
    lesson = DocxParser(sample_manual).parse_lesson(1)

    assert lesson.number == 1
    assert lesson.title == "Greetings and Introductions"
    assert len(lesson.time_blocks) == 3
    assert lesson.time_blocks[0].label == "0-5 minutes"
    assert lesson.time_blocks[1].start_min == 5
    assert lesson.time_blocks[2].end_min == 25

    slides = lesson.slides
    assert len(slides) >= 3
    assert "Hello" in slides[0].student_text
    assert "Greet students" in slides[0].teacher_notes
    assert slides[0].keywords == ["greeting", "hello", "classroom"]


def test_lesson_1_stops_before_lesson_2(sample_manual: Path):
    lesson = DocxParser(sample_manual).parse_lesson(1)
    all_student_text = " ".join(slide.student_text for slide in lesson.slides)
    assert "One, two, three" not in all_student_text
