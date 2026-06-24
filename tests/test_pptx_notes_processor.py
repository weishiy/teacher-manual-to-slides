from manual_to_slides.generators.pptx_notes_processor import split_visible_and_notes


def test_split_moves_chinese_teacher_line_to_notes():
    on_slide, notes = split_visible_and_notes(
        '⏰ 0–5 分钟 — 安全开场，热启动\n'
        'I am here. [ 🔊 normal ] [ 🐢 slower ]\n'
        '（中文，温和）："今天我们学英语。不用怕，不考试。只要听，只要跟我说。"'
    )
    assert any(line.startswith("⏰") for line in on_slide)
    assert any("[ 🔊 normal ]" in line for line in on_slide)
    assert notes
    assert any("今天我们学英语" in line for line in notes)


def test_split_keeps_lesson_title_on_slide():
    on_slide, notes = split_visible_and_notes("Lesson 1 – Hello. I Am Here.")
    assert on_slide == ["Lesson 1 – Hello. I Am Here."]
    assert notes == []


def test_split_moves_goal_details_to_notes():
    on_slide, notes = split_visible_and_notes(
        "今天我们学什么？ — Lesson Goals\n"
        "目标：学会开口\n"
        "主题：I am / You are"
    )
    assert on_slide == ["今天我们学什么？ — Lesson Goals"]
    assert any("目标" in line for line in notes)
