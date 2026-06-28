from manual_to_slides.models import Lesson, SlideContent, TimeBlock
from manual_to_slides.integrations.gamma_content import lesson_to_gamma_text, lesson_to_template_prompt


def test_lesson_to_gamma_text_has_card_sections():
    lesson = Lesson(
        number=2,
        title="In the Room. At the Door.",
        time_blocks=[
            TimeBlock(
                label="40-50 minutes",
                start_min=40,
                end_min=50,
                title="快速反应",
                slides=[
                    SlideContent(
                        title="快速反应",
                        student_text="It is on the table.\nIt is in the bag.",
                        teacher_notes="老师突然提问：Where is the pen?",
                    )
                ],
            )
        ],
    )
    text = lesson_to_gamma_text(lesson)
    assert "CARD 1 — Title Slide" in text
    assert "Lesson 2 – In the Room. At the Door." in text
    assert "40–50 minutes" in text
    assert "It is on the table." in text
    assert "ON SLIDE" in text
    assert "SPEAKER NOTES:" in text
    assert "⏰" not in text.split("ON SLIDE")[1].split("SPEAKER NOTES")[0]


def test_lesson_to_gamma_text_has_fourteen_cards_for_lesson_2():
    from pathlib import Path

    from manual_to_slides.parser.docx_parser import DocxParser

    docx = Path("data/input/Speaking Course manual 1-50 Common Words (1).docx")
    if not docx.exists():
        return
    lesson = DocxParser(docx).parse_lesson(2)
    text = lesson_to_gamma_text(lesson)
    cards = text.split("\n\n---\n\n")
    assert len(cards) == 14
    assert "CARD 9 — Break Time" in text
    assert "Break Time" in text


def test_template_prompt_requires_full_replacement():
    lesson = Lesson(number=2, title="In the Room", time_blocks=[])
    prompt = lesson_to_template_prompt(lesson)
    assert "Delete ALL old Lesson 1 text" in prompt
    assert "REPLACE CARD 1 WITH:" in prompt
