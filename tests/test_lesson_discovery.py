from manual_to_slides.utils.text import (
    find_best_lesson_index,
    find_next_lesson_index,
    score_lesson_header,
)


def test_prefers_emoji_lesson_header_over_colon_stub():
    paragraphs = [
        "Lesson 1: Greetings and Introductions",
        "0-5 minutes | Warm-up",
        "Student: Hello!",
        "Lesson 1–2: I am / You are / This is / It is (very safe)",
        "Appendix",
        "🌿 Lesson 1 – Hello. I Am Here.（2小时）",
        "⏰ 0–5分钟 安全开场，热启动",
        "I am here.",
        "🌼 Lesson 2 – In the Room. At the Door.（2小时）",
        "⏰ 0–5分钟 安全开场，热启动",
        "You are here.",
    ]

    lesson1_idx = find_best_lesson_index(paragraphs, 1)
    lesson2_idx = find_best_lesson_index(paragraphs, 2)

    assert lesson1_idx == 5
    assert paragraphs[lesson1_idx].startswith("🌿")
    assert lesson2_idx == 8
    assert "In the Room" in paragraphs[lesson2_idx]


def test_find_next_lesson_index_skips_toc_ranges():
    paragraphs = [
        "🌿 Lesson 1 – Hello. I Am Here.（2小时）",
        "⏰ 0–5分钟 安全开场，热启动",
        "Lesson 3–4: He is / She is / They are / We are",
        "🌼 Lesson 2 – In the Room. At the Door.（2小时）",
        "⏰ 0–5分钟 安全开场，热启动",
        "🌼 Lesson 3 – Next Topic.（2小时）",
    ]

    end = find_next_lesson_index(paragraphs, 0, 1)
    assert end == 3
    assert paragraphs[end].startswith("🌼 Lesson 2")


def test_score_lesson_header_favors_duration_and_time_blocks():
    paragraphs = [
        "Lesson 2: Numbers and Counting",
        "0-5 minutes | Review",
        "🌼 Lesson 2 – In the Room. At the Door.（2小时）",
        "⏰ 0–5分钟 安全开场，热启动",
    ]

    assert score_lesson_header(paragraphs[0], paragraphs, 0) < score_lesson_header(
        paragraphs[2], paragraphs, 2
    )
