from __future__ import annotations

import re

from manual_to_slides.generators.slide_format import (
    clean_english_line,
    extract_overview,
    format_time_block_for_notes,
    split_student_lines,
)
from manual_to_slides.models import Lesson
from manual_to_slides.integrations.gamma_card_layouts import build_lesson_cards
from manual_to_slides.utils.text import (
    find_best_lesson_index,
    is_english_student_line,
    match_lesson_header,
)


def discover_lesson_numbers(paragraphs: list[str]) -> list[int]:
    numbers: set[int] = set()
    for idx, line in enumerate(paragraphs):
        match = match_lesson_header(line)
        if match and find_best_lesson_index(paragraphs, int(match.group("number"))) == idx:
            numbers.add(int(match.group("number")))
    return sorted(numbers)


def _lesson_subtitle(lesson: Lesson) -> str:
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
    return subtitles.get(lesson.number, f"We learn the language of {lesson.title}.")


def _collect_english_lines(student_text: str, teacher_notes: str) -> list[str]:
    english, _ = split_student_lines(student_text)
    if english:
        return english

    lines: list[str] = []
    for raw in teacher_notes.splitlines():
        line = raw.strip()
        if not line:
            continue
        for pattern in (
            r"^板书[：:]\s*(.+)$",
            r"^Teacher[^:：]*[：:]\s*(.+)$",
            r"^老师[^:：]*[：:]\s*(.+)$",
            r"^(?:举茶|移动杯子|移动位置|举杯)[^:：]*[：:]\s*(.+)$",
        ):
            match = re.match(pattern, line, re.IGNORECASE)
            if match and re.search(r"[A-Za-z]{3,}", match.group(1)):
                lines.append(clean_english_line(match.group(1)))
                break
        else:
            if is_english_student_line(line):
                lines.append(clean_english_line(line))
    return lines


def _image_hint_for_slide(lesson_number: int, title: str, keywords: list[str]) -> str:
    lesson_hints = {
        2: {
            "复习": "a pen and cup on a classroom table",
            "新内容": "a classroom with door, table, cup of tea, and shop sign",
            "快速反应": "teacher pointing at pen on table and bag by door",
            "小结": "pen on table, bag, door, cup of tea, and small shop",
            "微故事强化": "cup of tea on table, bag at door, shop exterior, two people in room",
            "微故事": "simple story scene in a room with pen, bag, door, and tea",
            "阅读": "large readable English words with matching pictures",
            "写作": "student writing simple English sentences in notebook",
            "情绪锁定": "happy confident adult ESL students in classroom",
            "安全开场": "welcoming ESL classroom warm-up scene",
        },
        3: {
            "复习": "classroom review scene with pen and bag",
            "新词": "man and woman in simple classroom setting",
            "极简": "his pen and your bag on a table",
            "快速反应": "students pointing at he and she in classroom",
            "微故事": "family at home with father, mother, and house",
            "情境": "two students introducing family members",
            "There": "person pointing to something far away at the door",
            "阅读": "large print English sentences on handout",
            "写作": "student writing he/she/his/your sentences",
            "情绪锁定": "confident ESL students smiling in classroom",
        },
        4: {
            "复习": "small group reviewing together in classroom",
            "新词": "we and they together in a classroom",
            "极简": "group with one cup and all cups on table",
            "结构操练": "students practicing we/they/their together",
            "快速问答": "teacher asking group questions in classroom",
            "微故事": "family and friends together at home",
            "情境": "students describing family and group",
            "One": "one pen and all pens on a classroom table",
            "阅读": "reading worksheet with we/they sentences",
            "写作": "student writing we/they/their sentences",
            "情绪锁定": "happy group of ESL learners",
        },
        5: {
            "复习": "tea cups and water bottles on a table",
            "新词": "tea, milk, and water choices on a counter",
            "极简": "or/and/but choice cards with tea and milk",
            "控制操练": "student choosing tea or water",
            "快速问答": "teacher holding cup asking what is this",
            "微故事": "shop scene with tea, milk, and water",
            "情境": "two students in a shop dialogue",
            "微故事强化": "cup of tea and milk at a small shop",
            "阅读": "what/or/and/but words on large print page",
            "写作": "student writing tea or water sentences",
            "情绪锁定": "relaxed students with cups of tea",
        },
        6: {
            "复习": "classroom morning warm-up scene",
            "新词": "home, bus, and friends on the way to class",
            "极简": "person coming from home by bus with friend",
            "控制操练": "students practicing from/by/with sentences",
            "快速问答": "teacher asking how do you come to class",
            "微故事": "daily life journey from home by bus",
            "情境": "friends talking about their day together",
            "微故事强化": "group learning together and talking about tea",
            "阅读": "from/by/with/about sentences on handout",
            "写作": "student writing daily life sentences",
            "情绪锁定": "friends walking together after class",
        },
        7: {
            "复习": "classroom with books, pens, and tea",
            "新词": "pen, phone, book, and cup of tea",
            "极简": "I have / he has / we have objects on desk",
            "控制操练": "students showing what they have",
            "快速问答": "teacher asking what do you have",
            "微故事": "classroom scene with books, pens, and tea",
            "情境": "students in classroom saying what they have",
            "Have": "contrast of I have and he has with objects",
            "阅读": "have/has/can sentences on worksheet",
            "写作": "student writing have/has/can sentences",
            "情绪锁定": "student proudly holding a book in class",
        },
        8: {
            "复习": "calendar showing today and yesterday",
            "新词": "today versus yesterday at home and school",
            "极简": "today I am here, yesterday I was at home",
            "对比操练": "split image today and yesterday scenes",
            "快速问答": "teacher asking when were you at home",
            "微故事": "yesterday at home and school story scene",
            "情境": "students talking about yesterday",
            "Was": "was and were contrast with home and school",
            "阅读": "yesterday/today sentences on handout",
            "写作": "student writing was/were sentences",
            "情绪锁定": "student reflecting on yesterday in class",
        },
        9: {
            "复习": "calendar with yesterday and tomorrow",
            "新词": "tomorrow, choice, and planning scene",
            "极简": "will/if/which/how word cards",
            "控制操练": "students planning tomorrow activities",
            "微故事": "planning to go to shop tomorrow",
            "情境": "students choosing tea or water for tomorrow",
            "How": "how do we go by bus to the shop",
            "阅读": "will/if/which/how sentences on page",
            "写作": "student writing tomorrow plans",
            "情绪锁定": "hopeful students planning future",
        },
        10: {
            "全面复习": "all 50 words review collage in classroom",
            "综合微故事": "complete daily life scene with all vocabulary",
            "教室描述": "classroom with pen, bag, door, and table",
            "家庭描述": "family at home with he, she, we, they",
            "问答整合": "lively classroom Q&A practice",
            "阅读整合": "integrated reading worksheet all words",
            "写作整合": "student writing integrated sentences",
            "口语小测": "student speaking confidently to teacher",
            "情绪锁定": "celebrating completion of 10-lesson course",
        },
    }
    hints = lesson_hints.get(lesson_number, {})
    for key, hint in hints.items():
        if key in title:
            return f"Replace image with a warm, clear photo of: {hint}."

    english_keywords = [word for word in keywords if re.fullmatch(r"[A-Za-z]+", word)]
    if english_keywords:
        query = ", ".join(english_keywords[:3])
        return f"Replace image with a warm, clear photo of: {query}."

    return "Replace image with a warm, classroom-friendly photo that matches the slide vocabulary."


def _split_teacher_notes(teacher_notes: str) -> tuple[list[str], list[str]]:
    """Return (speaker_notes, on_slide_extras). Chinese stays in notes."""
    note_lines: list[str] = []
    for raw in teacher_notes.splitlines():
        line = raw.strip()
        if not line:
            continue
        note_lines.append(line)
    return note_lines, []


def _format_english_on_slide(english: list[str]) -> list[str]:
    return english


def _build_content_card(
    lesson: Lesson,
    block,
    slide,
    overview: dict[str, str] | None = None,
) -> str:
    time_note = format_time_block_for_notes(block.start_min, block.end_min, slide.title)
    english = _collect_english_lines(slide.student_text, slide.teacher_notes)
    note_lines, _ = _split_teacher_notes(slide.teacher_notes)

    on_slide: list[str] = []
    if english:
        on_slide.extend(_format_english_on_slide(english))

    speaker_notes = ["SPEAKER NOTES:", time_note]
    speaker_notes.append("[ 🔊 normal ] [ 🐢 slower ]")
    if note_lines:
        speaker_notes.extend(note_lines)

    image_hint = _image_hint_for_slide(lesson.number, slide.title, slide.keywords)
    card_label = f"CARD — {time_note}"
    on_slide_section = (
        "ON SLIDE (visible — English sentences ONLY, one sentence per line, no Chinese):"
        if on_slide
        else "ON SLIDE (visible — leave minimal; English sentences only when listed below):"
    )
    layout_rules = [
        "DELETE section titles, category labels, icons with instructions, and empty blue boxes.",
        "DELETE teaching explanations like 'We use in for...' or 'Now we look at...'.",
        "Move ALL deleted text to speaker notes.",
    ]
    return "\n".join(
        [
            card_label,
            on_slide_section,
            *on_slide,
            "",
            *speaker_notes,
            "",
            "LAYOUT INSTRUCTIONS:",
            *layout_rules,
            "",
            f"IMAGE: {image_hint}",
        ]
    )


def _break_card() -> str:
    return _card_from_parts(
        "CARD — Break Time",
        ["Break Time"],
        [
            "Break — 5–10 minutes",
            "休息10分钟（轻对话）",
            "Encourage light English conversation during the break.",
        ],
        layout=[
            "ONLY the words 'Break Time' on the slide.",
            "DELETE all other text, icons, and helper paragraphs from the visible slide.",
        ],
    )


def _card_from_parts(
    label: str,
    on_slide: list[str],
    speaker_notes: list[str],
    *,
    layout: list[str] | None = None,
) -> str:
    lines = [label, "ON SLIDE:", *on_slide, "", "SPEAKER NOTES:", *speaker_notes]
    if layout:
        lines.extend(["", "LAYOUT INSTRUCTIONS:", *layout])
    return "\n".join(lines)


def _needs_break_after(block, blocks, index: int) -> bool:
    if index + 1 >= len(blocks):
        return False
    next_block = blocks[index + 1]
    return block.end_min <= 55 and next_block.start_min >= 60


def lesson_to_gamma_text(lesson: Lesson) -> str:
    """Structured card input for Gamma generate+preserve mode."""
    custom_cards = build_lesson_cards(lesson)
    if custom_cards:
        return "\n\n---\n\n".join(custom_cards).strip()

    overview = extract_overview(lesson)
    cards: list[str] = []

    cards.append(
        "\n".join(
            [
                "CARD 1 — Title Slide",
                "ON SLIDE (visible — main title only):",
                f"Lesson {lesson.number} – {lesson.title}",
                "",
                "SPEAKER NOTES:",
                "Foundation Level · 2 Hours",
                _lesson_subtitle(lesson),
                "ESL FOUNDATION",
                f"LESSON {lesson.number}",
            ]
        )
    )

    cards.append(
        "\n".join(
            [
                "CARD 2 — Lesson Goals",
                "ON SLIDE:",
                "Lesson Goals",
                "I am ___",
                "You are ___",
                "This is ___",
                "It is not ___",
                *[
                    word.strip()
                    for word in overview["hf_words"].replace(" / ", " ").split()
                    if word.strip()
                ],
                "",
                "SPEAKER NOTES:",
                f"目标：{overview['goal']}",
                f"主题：{overview['theme']}",
                f"Subtitle: {_lesson_subtitle(lesson)}",
                f"高频词： {overview['hf_words']}",
                "",
                "LAYOUT INSTRUCTIONS:",
                "KEEP pattern lines and high-frequency words on the slide.",
                "DELETE empty blue boxes and helper sentences from the visible slide.",
            ]
        )
    )

    blocks = lesson.time_blocks
    for index, block in enumerate(blocks):
        for slide in block.slides:
            cards.append(_build_content_card(lesson, block, slide))
        if _needs_break_after(block, blocks, index):
            cards.append(_break_card())

    return "\n\n---\n\n".join(cards).strip()


def lesson_to_template_prompt(lesson: Lesson, *, reference_pptx: str | None = None) -> str:
    cards = lesson_to_gamma_text(lesson).split("\n\n---\n\n")
    mapped_cards = []
    for index, card in enumerate(cards, start=1):
        mapped_cards.append(f"REPLACE CARD {index} WITH:\n{card.strip()}")

    card_mapping = "\n\n".join(mapped_cards)
    reference = reference_pptx or "data/input/Lesson 1.pptx"
    source_note = (
        "Content source: Course1-10.txt (exact DISPLAY ON SLIDE lines).\n"
        if lesson.source_format == "course_txt"
        else ""
    )
    return (
        f"IMPORTANT: Transform this template from Lesson 1 into Lesson {lesson.number}.\n"
        f"Lesson title: {lesson.title}\n"
        f"Visual/style reference: {reference}\n"
        f"{source_note}"
        "Delete ALL old Lesson 1 text ('Hello. I Am Here.', 'I am here', etc.).\n"
        "Keep the exact same visual design, layout, colors, icons, spacing, fonts, and card count.\n"
        "Replace 100% of the text on every card using the mappings below.\n"
        "CRITICAL LAYOUT: Each card has ON SLIDE, SPEAKER NOTES, and LAYOUT INSTRUCTIONS.\n"
        "- ON SLIDE = only the exact English lines listed under ON SLIDE. One sentence per line.\n"
        "- NO Chinese on the visible slide. NO time headers. NO section subtitles.\n"
        "- DELETE empty decorative boxes, icons with instructions, and teaching paragraphs "
        "from the visible slide even if the template had them before.\n"
        "- SPEAKER NOTES = time block, Chinese, teacher instructions, 板书, audio markers.\n"
        "- Follow LAYOUT INSTRUCTIONS exactly on every card.\n"
        "Replace every image so it matches the IMAGE instruction on each card "
        "(cup, table, bag, door, shop, room, pen, tea, etc.).\n\n"
        f"{card_mapping}"
    )


def estimate_num_cards(lesson: Lesson) -> int:
    custom = build_lesson_cards(lesson)
    if custom:
        return len(custom)
    return max(3, min(2 + len(lesson.slides), 30))


def sanitize_filename(value: str) -> str:
    cleaned = re.sub(r"[^\w\- ]+", "", value, flags=re.UNICODE).strip()
    return cleaned.replace(" ", "-")[:80] or "lesson"
