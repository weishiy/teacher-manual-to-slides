from manual_to_slides.utils.text import (
    extract_keywords,
    infer_image_keywords,
    is_english_student_line,
    is_student_line,
    is_teacher_instruction_line,
    is_teacher_line,
    match_lesson_header,
    parse_time_block_header,
    strip_label_prefix,
    TEACHER_LABELS,
)


def test_parse_time_block_header_with_title():
    result = parse_time_block_header("0–5 minutes | Warm-up")
    assert result == (0, 5, "Warm-up")


def test_parse_time_block_header_chinese():
    result = parse_time_block_header("⏰ 0–5分钟 安全开场，热启动")
    assert result == (0, 5, "安全开场，热启动")


def test_parse_time_block_header_chinese_no_minutes():
    result = parse_time_block_header("⏰ 0–10 复习唤醒（高速循环）")
    assert result == (0, 10, "复习唤醒（高速循环）")


def test_parse_time_block_header_without_title():
    result = parse_time_block_header("5-15 min")
    assert result == (5, 15, "")


def test_lesson_header_matching():
    match = match_lesson_header("🌿 Lesson 1 – Hello. I Am Here.（2小时）")
    assert match is not None
    assert match.group("number") == "1"
    assert "Hello" in match.group("title")
    assert match_lesson_header("Lesson 1–2: I am / You are") is None


def test_teacher_and_student_labels():
    assert is_teacher_line("Teacher: Model the greeting.")
    assert is_student_line("学生: 你好！")
    assert strip_label_prefix("教师: 示范发音", TEACHER_LABELS) == "示范发音"


def test_bilingual_line_classification():
    assert is_english_student_line("I am here. You are here.")
    assert is_teacher_instruction_line("老师慢速读：")
    assert is_teacher_instruction_line("第一轮：只听")


def test_extract_keywords():
    assert extract_keywords("Keywords: hello, classroom, greeting") == [
        "hello",
        "classroom",
        "greeting",
    ]


def test_infer_image_keywords():
    keywords = infer_image_keywords("This is a cup. The cup is on the table.")
    assert "cup" in keywords
    assert "table" in keywords
