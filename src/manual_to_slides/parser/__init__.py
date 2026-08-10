from __future__ import annotations

from pathlib import Path

from manual_to_slides.parser.course_docx_parser import CourseDocxParser, is_course_docx
from manual_to_slides.parser.course_txt_parser import CourseTxtParser, is_course_txt
from manual_to_slides.parser.docx_parser import DocxParser


def get_docx_parser(docx_path: str | Path):
    """Return the parser appropriate for the input document format."""
    path = Path(docx_path)
    if is_course_txt(path):
        return CourseTxtParser(path)
    if is_course_docx(path):
        return CourseDocxParser(path)
    return DocxParser(path)
