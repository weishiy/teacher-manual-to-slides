from manual_to_slides.generators.slide_format import (
    clean_english_line,
    extract_overview,
    format_time_header,
    split_student_lines,
)


def test_format_time_header():
    assert format_time_header(0, 5, "安全开场，热启动") == "⏰ 0–5分钟 安全开场，热启动"


def test_clean_english_line():
    assert clean_english_line("I am here. 学生听。") == "I am here."


def test_split_student_lines():
    english, chinese = split_student_lines("I am here.\n老师慢速读：")
    assert english == ["I am here."]
    assert chinese == ["老师慢速读："]


def test_extract_overview_keywords():
    from manual_to_slides.models import Lesson, SlideContent, TimeBlock

    lesson = Lesson(
        number=1,
        title="Hello",
        time_blocks=[
            TimeBlock(
                label="0-5 minutes",
                start_min=0,
                end_min=5,
                title="warm up",
                slides=[
                    SlideContent(
                        title="warm up",
                        student_text="I am here.\nYou are here.",
                        teacher_notes="目标词：the / a / in / on",
                    )
                ],
            )
        ],
    )
    overview = extract_overview(lesson)
    assert "I am" in overview["theme"]
    assert "the" in overview["hf_words"]
