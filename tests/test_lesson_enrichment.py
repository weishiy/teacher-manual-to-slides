from manual_to_slides.models import Lesson, SlideContent, TimeBlock
from manual_to_slides.parser.lesson_enrichment import enrich_lesson
from manual_to_slides.utils.text import extract_student_response_line


def test_extract_student_response_prefers_full_label():
    assert extract_student_response_line("学生必须回答：It is on the table.") == "It is on the table."


def test_enrich_lesson_2_adds_micro_story_reinforcement():
    lesson = Lesson(
        number=2,
        title="In the Room. At the Door.",
        time_blocks=[
            TimeBlock(
                label="80-95 minutes",
                start_min=80,
                end_min=95,
                title="微故事强化",
                slides=[
                    SlideContent(
                        title="微故事强化",
                        student_text="",
                        teacher_notes="",
                    )
                ],
            )
        ],
    )
    enriched = enrich_lesson(lesson)
    micro_story = next(
        block for block in enriched.time_blocks if block.start_min == 80 and block.end_min == 95
    )
    student_text = micro_story.slides[0].student_text
    assert "The cup is on the table." in student_text
    assert "It is a cup of tea." in student_text
    assert "The bag is at the door." in student_text
    assert "I go to the shop." in student_text
    assert "You are in the room with me." in student_text
