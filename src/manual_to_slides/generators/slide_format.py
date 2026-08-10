from __future__ import annotations

import re

from manual_to_slides.models import Lesson, SlideContent


def format_time_header(start_min: int, end_min: int, title: str) -> str:
    title = title.strip()
    if title:
        return f"⏰ {start_min}–{end_min}分钟 {title}"
    return f"⏰ {start_min}–{end_min}分钟"


def format_time_block_for_notes(start_min: int, end_min: int, title: str) -> str:
    """English time label for speaker notes (no Chinese on slides)."""
    title = title.strip()
    if title:
        return f"{start_min}–{end_min} minutes | {title}"
    return f"{start_min}–{end_min} minutes"


_AUDIO_MARKER_PATTERN = re.compile(
    r"\s*\[\s*🔊\s*normal\s*\]\s*\[\s*🐢\s*slower\s*\]\s*",
    re.IGNORECASE,
)


def strip_audio_markers(line: str) -> str:
    return _AUDIO_MARKER_PATTERN.sub("", line).strip()


def is_slide_english_sentence(line: str) -> bool:
    """True when a line is a clean English practice sentence for the slide body."""
    cleaned = strip_audio_markers(line.strip())
    if not cleaned:
        return False
    if re.search(r"[\u4e00-\u9fff]", cleaned):
        return False
    if cleaned.startswith("⏰"):
        return False
    latin = len(re.findall(r"[A-Za-z]", cleaned))
    return latin >= 3


def split_student_lines(text: str) -> tuple[list[str], list[str]]:
    english: list[str] = []
    chinese: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        cleaned = clean_english_line(line)
        latin = len(re.findall(r"[A-Za-z]", cleaned))
        han = len(re.findall(r"[\u4e00-\u9fff]", line))
        if latin >= 3 and latin >= han:
            english.append(cleaned)
        else:
            chinese.append(line)
    return english, chinese


def clean_english_line(line: str) -> str:
    if not re.search(r"[\u4e00-\u9fff]", line):
        return line.strip()

    match = re.match(r"^(.+?)(?=[\u4e00-\u9fff]|$)", line)
    if not match:
        return line.strip()

    english = match.group(1).strip(" -–—:：")
    if len(re.findall(r"[A-Za-z]", english)) >= 3:
        return english
    return line.strip()


def extract_overview(lesson: Lesson) -> dict[str, str]:
    if lesson.source_format == "course":
        goals = {
            1: "学会开口",
            2: "学会说位置",
            3: "学会说他/她",
            4: "学会说我们/他们",
            5: "学会提问和选择",
            6: "学会表达日常生活",
            7: "学会说我有/我能",
            8: "学会说昨天",
            9: "学会说明天和如果",
            10: "学会综合表达",
        }
        return {
            "goal": goals.get(lesson.number, "学会开口"),
            "theme": lesson.theme or lesson.title,
            "subtitle": lesson.subtitle or lesson.title,
            "hf_words": lesson.hf_words or "the / a / in / on / at / to / of",
        }

    all_student = "\n".join(slide.student_text for slide in lesson.slides)
    all_teacher = "\n".join(slide.teacher_notes for slide in lesson.slides)
    all_text = f"{all_student}\n{all_teacher}"

    patterns: list[str] = []
    for pattern in (
        "I am",
        "You are",
        "We are",
        "He is",
        "She is",
        "They are",
        "This is",
        "It is not",
        "It is",
        "The pen",
        "I go to",
    ):
        if pattern.lower() in all_text.lower() and pattern not in patterns:
            patterns.append(pattern)

    theme = " / ".join(patterns[:6]) if patterns else lesson.title
    hf_words = _extract_high_frequency_words(lesson)

    goals = {
        1: "学会开口",
        2: "学会说位置",
        3: "学会说他/她",
        4: "学会说我们/他们",
        5: "学会提问和选择",
        6: "学会表达日常生活",
        7: "学会说我有/我能",
        8: "学会说昨天",
        9: "学会说明天和如果",
        10: "学会综合表达",
    }

    return {
        "goal": goals.get(lesson.number, "学会开口"),
        "theme": theme,
        "subtitle": lesson.title,
        "hf_words": hf_words,
    }


def _extract_high_frequency_words(lesson: Lesson) -> str:
    for slide in lesson.slides:
        for line in slide.teacher_notes.splitlines():
            match = re.search(r"目标词[：:]\s*(.+)", line)
            if match:
                words = re.split(r"[/／\s]+", match.group(1).strip())
                cleaned = [w for w in words if re.fullmatch(r"[A-Za-z]+", w)]
                if cleaned:
                    return " / ".join(cleaned)

    defaults = ["the", "a", "in", "on", "at", "to", "of"]
    return " / ".join(defaults)
