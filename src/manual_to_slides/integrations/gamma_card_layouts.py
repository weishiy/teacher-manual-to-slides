from __future__ import annotations

from manual_to_slides.generators.slide_format import extract_overview, format_time_block_for_notes
from manual_to_slides.models import Lesson, TimeBlock


def _hf_words_lines(hf_words: str) -> list[str]:
    return [word.strip() for word in hf_words.replace(" / ", " ").split() if word.strip()]


def _lesson_subtitle(lesson_number: int) -> str:
    subtitles = {
        1: "We learn to say who we are — one clear, confident sentence at a time.",
        2: "We learn to say where things are — in, on, at, and go to.",
        3: "We learn to talk about he, she, his, and your.",
        4: "We learn to say we are together and they are here.",
        5: "We learn to ask, choose, and connect ideas with or, and, and but.",
        6: "We learn to talk about daily life — from, by, with, about, and as.",
        7: "We learn to say what we have and what we can do.",
        8: "We learn to talk about yesterday with was and were.",
        9: "We learn to talk about tomorrow with will, if, which, and how.",
        10: "We bring all 50 words together — speaking, reading, and writing as one.",
    }
    return subtitles.get(lesson_number, "")


def _core_patterns(lesson_number: int) -> list[str]:
    patterns = {
        1: ["I am ___", "You are ___", "This is ___", "It is not ___"],
        2: ["It is in the ___", "It is on the ___", "I am at the ___", "I go to the ___"],
        3: ["He is ___", "She is ___", "This is his ___", "This is your ___"],
        4: ["We are ___", "They are ___", "Their ___ is ___", "One ___ / All ___"],
        5: ["Tea or ___?", "Tea and ___", "I like tea, ___ I like milk.", "What is this?"],
        6: ["I come from ___", "I go by ___", "I am with ___", "I talk about ___"],
        7: ["I have a ___", "He has a ___", "We have ___", "I can ___"],
        8: ["Yesterday I was ___", "Today I am ___", "He was ___", "We were ___"],
        9: ["I will ___", "If you ___, we will ___", "Which ___?", "How do we ___?"],
        10: ["I am ___", "We are ___", "I have ___", "Yesterday I was ___"],
    }
    return patterns.get(lesson_number, ["I am ___", "You are ___", "This is ___", "It is not ___"])


def _closing_lines(lesson_number: int) -> list[str]:
    if lesson_number == 10:
        return ["We can say it together.", "See you in the next class."]
    return ["We are here.", "See you in the next class."]


def _card(
    label: str,
    on_slide: list[str],
    speaker_notes: list[str],
    *,
    layout: list[str] | None = None,
    image: str = "",
) -> str:
    lines = [label, "ON SLIDE:"]
    lines.extend(on_slide or ["(minimal — follow LAYOUT INSTRUCTIONS)"])
    lines.append("")
    lines.append("SPEAKER NOTES:")
    lines.extend(speaker_notes)
    if layout:
        lines.append("")
        lines.append("LAYOUT INSTRUCTIONS:")
        lines.extend(layout)
    if image:
        lines.append("")
        lines.append(f"IMAGE: {image}")
    return "\n".join(lines)


def _collect_english(block: TimeBlock | None) -> list[str]:
    if not block or not block.slides:
        return []
    from manual_to_slides.integrations.gamma_content import _collect_english_lines

    slide = block.slides[0]
    return _collect_english_lines(slide.student_text, slide.teacher_notes)


def _block_notes(block: TimeBlock | None, extra: list[str] | None = None) -> list[str]:
    lines: list[str] = []
    if block and block.slides:
        slide = block.slides[0]
        lines.append(format_time_block_for_notes(block.start_min, block.end_min, slide.title))
        lines.append("[ 🔊 normal ] [ 🐢 slower ]")
        if slide.teacher_notes.strip():
            lines.extend(line for line in slide.teacher_notes.splitlines() if line.strip())
    if extra:
        lines.extend(extra)
    return lines


def _pick_block(
    blocks: list[TimeBlock],
    *,
    used: set[int],
    start: int | None = None,
    start_range: tuple[int, int] | None = None,
    keywords: tuple[str, ...] = (),
) -> TimeBlock | None:
    if start is not None:
        for block in blocks:
            if block.start_min == start and block.start_min not in used:
                used.add(block.start_min)
                return block

    candidates = [b for b in blocks if b.start_min not in used]
    if keywords:
        for block in sorted(candidates, key=lambda item: item.start_min):
            title = block.title or ""
            if any(keyword in title for keyword in keywords):
                used.add(block.start_min)
                return block

    if start_range is not None:
        low, high = start_range
        for block in sorted(candidates, key=lambda item: item.start_min):
            if low <= block.start_min < high:
                used.add(block.start_min)
                return block

    return None


def _split_lines(lines: list[str], *, part: str) -> list[str]:
    if not lines:
        return []
    if len(lines) <= 3:
        return lines if part == "all" else (lines if part == "first" else [])
    mid = max(2, len(lines) // 2)
    if part == "first":
        return lines[:mid]
    if part == "second":
        return lines[mid:]
    return lines


def _writing_lines(block: TimeBlock | None, lesson_number: int) -> list[str]:
    english = _collect_english(block)
    if english:
        return english
    defaults = {
        1: ["I am ___________.", "This is ___________.", "It is not ___________."],
        2: ["The pen is on the ______.", "The bag is in the ______.", "I go to the ______."],
        3: ["He is ______.", "She is ______.", "This is his ______."],
        4: ["We are ______.", "They are ______.", "Their ______ is here."],
        5: ["Tea or ______?", "I like tea ______ milk.", "What is ______?"],
        6: ["I come from ______.", "I go by ______.", "I am with ______."],
        7: ["I have a ______.", "He has a ______.", "We have ______."],
        8: ["Yesterday I was ______.", "Today I am ______.", "He was ______."],
        9: ["I will ______.", "If you ______, we will ______.", "How do we ______?"],
        10: ["I am ______.", "Yesterday I was ______.", "Tomorrow I will ______."],
    }
    return defaults.get(lesson_number, defaults[1])


def build_standard_lesson_cards(lesson: Lesson) -> list[str]:
    """14-card layout matching the Lesson 1 v2 template structure."""
    overview = extract_overview(lesson)
    hf_lines = _hf_words_lines(overview["hf_words"])
    hf_display = " / ".join(hf_lines) if hf_lines else "the / a / in / on / at / to / of"
    patterns = _core_patterns(lesson.number)
    if lesson.pattern_lines:
        patterns = lesson.pattern_lines
    subtitle = lesson.subtitle or _lesson_subtitle(lesson.number)
    blocks = sorted(lesson.time_blocks, key=lambda item: item.start_min)
    by_start = {block.start_min: block for block in blocks}
    used: set[int] = set()

    def block_at(start: int) -> TimeBlock | None:
        block = by_start.get(start)
        if block and start not in used:
            used.add(start)
            return block
        return None

    warm = _pick_block(blocks, used=used, start=0) or _pick_block(
        blocks, used=used, start_range=(0, 10), keywords=("开场", "复习", "唤醒")
    )
    listen = _pick_block(blocks, used=used, start_range=(5, 16), keywords=("复习", "听觉", "问答"))
    patterns_block = _pick_block(
        blocks, used=used, start_range=(10, 36), keywords=("新内容", "极简", "结构", "新词")
    )
    hf_block = _pick_block(blocks, used=used, start_range=(20, 40), keywords=("高频", "目标"))
    rapid = _pick_block(blocks, used=used, start_range=(35, 51), keywords=("快速", "反应", "问答"))
    summary = _pick_block(blocks, used=used, start_range=(45, 61), keywords=("小结", "信心"))
    real_life = _pick_block(
        blocks, used=used, start_range=(60, 76), keywords=("情境", "对话", "Real")
    ) or _pick_block(blocks, used=used, start_range=(65, 86), keywords=("情境", "对话"))
    micro = _pick_block(blocks, used=used, start_range=(75, 91), keywords=("微故事强化",)) or _pick_block(
        blocks, used=used, start_range=(70, 86), keywords=("微故事",)
    )
    reading = _pick_block(blocks, used=used, start_range=(85, 106), keywords=("阅读",))
    writing = block_at(105) or _pick_block(
        blocks, used=used, start_range=(105, 116), keywords=("写作",)
    )
    closing = block_at(115) or _pick_block(
        blocks, used=used, start_range=(115, 121), keywords=("情绪", "收尾")
    )

    if patterns_block is None:
        patterns_block = _pick_block(blocks, used=used, start_range=(10, 36))
    if listen is None:
        listen = _pick_block(blocks, used=used, start_range=(5, 20))
    if rapid is None:
        rapid = _pick_block(blocks, used=used, start_range=(30, 55))
    if summary is None:
        summary = _pick_block(blocks, used=used, start_range=(40, 65))
    if real_life is None:
        real_life = _pick_block(blocks, used=used, start_range=(65, 90))
    if micro is None:
        micro = _pick_block(blocks, used=used, start_range=(75, 96))
    if reading is None:
        reading = _pick_block(blocks, used=used, start_range=(85, 110))

    pattern_english = _split_lines(_collect_english(patterns_block), part="first") or patterns[:4]
    hf_english = _split_lines(_collect_english(patterns_block or hf_block), part="second")
    if not hf_english:
        hf_english = _collect_english(hf_block) or _collect_english(patterns_block)[-3:]

    warm_english = _collect_english(warm) or ["I am here."]
    closing_english = _collect_english(closing) or _closing_lines(lesson.number)

    return [
        _card(
            "CARD 1 — Title Slide",
            [f"Lesson {lesson.number} – {lesson.title}"],
            [
                "Foundation Level · 2 Hours",
                subtitle,
                "ESL FOUNDATION",
                f"LESSON {lesson.number}",
            ],
            layout=[
                "Keep only the lesson title on the visible slide.",
                "DELETE subtitle lines, duration, and level badges from the slide body.",
            ],
            image="welcoming ESL classroom",
        ),
        _card(
            "CARD 2 — Lesson Goals",
            ["Lesson Goals", *patterns[:4], *hf_lines],
            [
                f"目标：{overview['goal']}",
                f"主题：{overview['theme']}",
                f"Subtitle: {subtitle}",
                f"高频词： {overview['hf_words']}",
            ],
            layout=[
                "KEEP the four pattern lines and all high-frequency words on the slide.",
                "DELETE empty blue boxes with no text.",
                "DELETE helper sentences and category labels from the visible slide.",
                "Move all Chinese and explanatory English to speaker notes.",
            ],
            image="simple English sentence patterns on a classroom board",
        ),
        _card(
            "CARD 3 — Warm-up",
            warm_english,
            _block_notes(warm),
            layout=[
                "ONLY the English practice sentence(s) on the slide.",
                "DELETE time headers, subtitles, and all Chinese.",
            ],
            image="welcoming ESL classroom warm-up",
        ),
        _card(
            "CARD 4 — Listening / Review",
            _collect_english(listen),
            _block_notes(listen),
            layout=[
                "ONLY English practice sentences on the slide.",
                "DELETE category labels like People / Things / Location.",
                "DELETE section titles and teaching explanations.",
            ],
            image="students listening in classroom",
        ),
        _card(
            "CARD 5 — Patterns",
            pattern_english,
            _block_notes(patterns_block),
            layout=[
                "ONLY the English example sentences on the slide.",
                "DELETE 'Pattern Practice' title and all teaching explanations.",
            ],
            image="students practicing sentence patterns",
        ),
        _card(
            "CARD 6 — High-frequency words",
            [hf_display, *hf_english[:3]],
            _block_notes(hf_block or patterns_block),
            layout=[
                "KEEP the target-word line and example sentences.",
                "DELETE explanatory lines like 'We use in for...'.",
                "DELETE section titles and long intro paragraphs.",
            ],
            image="cup, tea, bag, door, classroom objects",
        ),
        _card(
            "CARD 7 — Rapid Q&A",
            _collect_english(rapid),
            _block_notes(rapid),
            layout=[
                "ONLY the English Q&A example sentences on the slide.",
                "DELETE 'Rapid Q&A' and all drill instructions.",
            ],
            image="teacher asking questions in classroom",
        ),
        _card(
            "CARD 8 — Summary",
            _collect_english(summary),
            _block_notes(summary),
            layout=[
                "ONLY the summary English sentences on the slide.",
                "DELETE 'Class Read-Aloud' title and progress paragraphs.",
            ],
            image="students reading together confidently",
        ),
        _card(
            "CARD 9 — Break Time",
            ["Break Time"],
            [
                "Break — 5–10 minutes",
                "休息10分钟（轻对话）",
                "Encourage light English conversation during the break.",
            ],
            layout=[
                "ONLY the words 'Break Time' on the slide.",
                "DELETE helper text, icons, and 'Try saying…' from the visible slide.",
            ],
            image="relaxed classroom break",
        ),
        _card(
            "CARD 10 — Real-life practice",
            _collect_english(real_life)[:4],
            _block_notes(real_life),
            layout=[
                "ONLY the English dialogue or example lines on the slide.",
                "DELETE scenario titles and all explanatory text.",
                "Move dialogue context to speaker notes.",
            ],
            image="real-life English conversation scene",
        ),
        _card(
            "CARD 11 — Mini story",
            _collect_english(micro)[:5],
            _block_notes(micro),
            layout=[
                "ONLY the micro-story English sentences on the slide.",
                "DELETE 'Mini Story', icons, and teaching instructions.",
            ],
            image="simple story scene matching lesson vocabulary",
        ),
        _card(
            "CARD 12 — Reading",
            _collect_english(reading)[:4],
            _block_notes(reading, extra=["Circle target words. Write each word three times."]),
            layout=[
                "ONLY the reading sentences on the slide.",
                "DELETE task boxes, checklists, and section titles.",
                "Move circle/write instructions to speaker notes.",
            ],
            image="large print English reading handout",
        ),
        _card(
            "CARD 13 — Writing",
            _writing_lines(writing, lesson.number),
            _block_notes(writing),
            layout=[
                "ONLY the fill-in-the-blank lines on the slide.",
                "DELETE 'Fill in the Blanks' title and encouragement paragraphs.",
            ],
            image="student writing simple English sentences",
        ),
        _card(
            "CARD 14 — Closing",
            closing_english[:2],
            _block_notes(closing, extra=["老师（中文，温和）：“你今天说得很好。下次见。”"]),
            layout=[
                "ONLY the closing English lines on the slide.",
                "DELETE 'Lesson Complete', recap boxes, and celebration blocks.",
            ],
            image="happy confident ESL students at end of class",
        ),
    ]


def build_lesson_1_cards(lesson: Lesson) -> list[str]:
    return build_lesson_cards(lesson) or build_standard_lesson_cards(lesson)


def build_lesson_cards(lesson: Lesson) -> list[str] | None:
    if lesson.source_format == "course_txt" and lesson.slide_lines:
        return build_course_txt_cards(lesson)
    if 1 <= lesson.number <= 10:
        return build_standard_lesson_cards(lesson)
    return None


def build_course_txt_cards(lesson: Lesson) -> list[str]:
    """Build 14 Gamma cards directly from Course1-10.txt slide lines."""
    specs = _course_txt_slide_specs()
    cards: list[str] = []
    for index, lines in enumerate(lesson.slide_lines):
        spec = specs[index] if index < len(specs) else specs[-1]
        cards.append(
            _card(
                spec["title"],
                lines,
                spec.get("notes", []),
                layout=spec.get("layout"),
                image=spec.get("image", ""),
            )
        )
    return cards


def _course_txt_slide_specs() -> list[dict]:
    return [
        {
            "title": "CARD 1 — Title Slide",
            "notes": ["Foundation Level · 2 Hours", "ESL FOUNDATION"],
            "layout": [
                "Keep only the lesson title and subtitle on the visible slide.",
                "DELETE duration badges and helper labels from the slide body.",
            ],
            "image": "welcoming ESL classroom",
        },
        {
            "title": "CARD 2 — Lesson Goals",
            "notes": ["Move all Chinese and explanatory English to speaker notes."],
            "layout": [
                "KEEP Core Structures and High-Frequency Words on the slide.",
                "DELETE empty boxes and helper sentences from the visible slide.",
            ],
            "image": "simple English sentence patterns on a classroom board",
        },
        {
            "title": "CARD 3 — Warm-up",
            "layout": [
                "ONLY the English practice sentence(s) on the slide.",
                "Maximum 6 English lines; shorten or wrap if needed.",
                "DELETE time headers, subtitles, and all Chinese.",
            ],
            "image": "welcoming ESL classroom warm-up",
        },
        {
            "title": "CARD 4 — Language Build",
            "layout": [
                "ONLY English practice sentences on the slide.",
                "DELETE section titles and teaching explanations.",
            ],
            "image": "students listening in classroom",
        },
        {
            "title": "CARD 5 — Structure Practice",
            "layout": [
                "ONLY the English example sentences on the slide.",
                "DELETE teaching explanations.",
            ],
            "image": "students practicing sentence patterns",
        },
        {
            "title": "CARD 6 — Word / Phrase Practice",
            "layout": [
                "KEEP target words and example sentences.",
                "DELETE explanatory paragraphs.",
            ],
            "image": "cup, tea, bag, door, classroom objects",
        },
        {
            "title": "CARD 7 — Q&A",
            "layout": [
                "ONLY the English Q&A example sentences on the slide.",
                "DELETE drill instructions.",
            ],
            "image": "teacher asking questions in classroom",
        },
        {
            "title": "CARD 8 — Review",
            "layout": [
                "ONLY the summary English sentences on the slide.",
                "DELETE progress paragraphs.",
            ],
            "image": "students reading together confidently",
        },
        {
            "title": "CARD 9 — Break Time",
            "notes": ["Break — 5–10 minutes", "Encourage light English conversation."],
            "layout": [
                "ONLY the words 'Break Time' on the slide.",
                "DELETE helper text from the visible slide.",
            ],
            "image": "relaxed classroom break",
        },
        {
            "title": "CARD 10 — Situational Practice",
            "layout": [
                "ONLY the English practice lines on the slide — one line per question or sentence.",
                "Do NOT use scene headers like 'At the Shop' or two-column dialogue layouts.",
                "Move dialogue context to speaker notes.",
            ],
            "image": "real-life English conversation scene",
        },
        {
            "title": "CARD 11 — Integration",
            "layout": [
                "ONLY the integrated English sentences on the slide.",
                "DELETE teaching instructions.",
            ],
            "image": "simple story scene matching lesson vocabulary",
        },
        {
            "title": "CARD 12 — Reading",
            "notes": ["Circle target words. Write each word three times."],
            "layout": [
                "ONLY the reading sentences on the slide.",
                "Move circle/write instructions to speaker notes.",
            ],
            "image": "large print English reading handout",
        },
        {
            "title": "CARD 13 — Writing",
            "layout": [
                "ONLY the fill-in-the-blank lines on the slide.",
                "DELETE encouragement paragraphs.",
            ],
            "image": "student writing simple English sentences",
        },
        {
            "title": "CARD 14 — Closing",
            "notes": ["老师（中文，温和）：“你今天说得很好。下次见。”"],
            "layout": [
                "ONLY the closing English lines on the slide.",
                "DELETE recap boxes and celebration blocks.",
            ],
            "image": "happy confident ESL students at end of class",
        },
    ]
