from pathlib import Path

from manual_to_slides.generators.warmup_notes_inserter import (
    extract_opening_block_raw,
    format_opening_notes,
)
from manual_to_slides.parser.docx_parser import DocxParser


def test_extract_opening_block_raw_lesson_1():
    docx = Path("data/input/Speaking Course manual 1-50 Common Words (1).docx")
    if not docx.exists():
        return
    raw = extract_opening_block_raw(docx, 1)
    assert "0–5分钟" in raw
    assert "I am here." in raw
    assert "全班跟读" in raw


def test_format_opening_notes_appends_supplement_student_lines():
    from manual_to_slides.models import Lesson, SlideContent, TimeBlock

    block = TimeBlock(
        label="0-10 minutes",
        start_min=0,
        end_min=10,
        title="复习唤醒（快速）",
        slides=[
            SlideContent(
                title="复习唤醒（快速）",
                student_text="He is here.\nShe is here.",
                teacher_notes="先复习。",
            )
        ],
    )
    notes = format_opening_notes(block, "⏰ 0–10分钟 复习唤醒（快速）\n老师（中文）：先复习。")
    assert "He is here." in notes
    assert "先复习" in notes
