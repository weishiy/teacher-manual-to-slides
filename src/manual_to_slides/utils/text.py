from __future__ import annotations

import re

# Teacher / student section labels (English + Chinese variants)
TEACHER_LABELS = (
    "teacher",
    "teacher notes",
    "teacher instructions",
    "teaching notes",
    "facilitator",
    "教师",
    "老师",
    "师",
)
STUDENT_LABELS = (
    "student",
    "students",
    "student activity",
    "student-facing",
    "learner",
    "learners",
    "学生",
    "学员",
)
KEYWORD_LABELS = ("keywords", "keyword", "关键词", "关键字", "image keywords")

STUDENT_RESPONSE_PATTERN = re.compile(
    r"^(?:学生必须回答|学生|Student)\s*[:：]\s*(.+)$",
    re.IGNORECASE,
)

DEMO_ENGLISH_PATTERN = re.compile(
    r"^(?:老师|Teacher|举茶|移动杯子|移动位置|老师举杯|举杯)"
    r"[^:：]*[：:]\s*(.+)$",
    re.IGNORECASE,
)

TEACHER_MARKERS = (
    "老师",
    "Teacher",
    "板书",
    "中文",
    "目标词",
    "第一轮",
    "第二轮",
    "第三轮",
    "全班",
    "节奏",
    "模拟",
    "然后",
    "马上",
    "不断",
    "动作",
    "巡视",
    "发大",
    "任务",
    "停3秒",
    "重复",
    "跟读",
    "提问",
)

SKIP_LINE_MARKERS = ("休息", "轻对话", "连接第二小时", "连接下面的课程")

COMMON_IMAGE_STOPWORDS = {
    "the",
    "a",
    "an",
    "is",
    "are",
    "am",
    "was",
    "were",
    "not",
    "in",
    "on",
    "at",
    "to",
    "of",
    "it",
    "this",
    "that",
    "i",
    "you",
    "he",
    "she",
    "they",
    "we",
    "my",
    "your",
    "here",
    "there",
    "too",
    "big",
    "happy",
    "hot",
    "listen",
    "together",
    "what",
    "where",
    "can",
    "see",
    "next",
    "class",
    "speak",
    "english",
}

# Time block: "0–5 minutes | Warm-up" or "5-15 min"
TIME_BLOCK_PATTERN = re.compile(
    r"^(?P<start>\d+)\s*[-–—]\s*(?P<end>\d+)\s*(?:minutes?|mins?|min)"
    r"(?:\s*[|｜:：\-–—]\s*(?P<title>.+))?$",
    re.IGNORECASE,
)
# Chinese time block: "⏰ 0–5分钟 安全开场，热启动" or "⏰ 0–10 复习唤醒"
CHINESE_TIME_BLOCK_PATTERN = re.compile(
    r"^[⏰\s]*(?P<start>\d+)\s*[-–—]\s*(?P<end>\d+)\s*分钟\s*(?P<title>.+)$",
    re.IGNORECASE,
)
CHINESE_TIME_BLOCK_NO_MIN_PATTERN = re.compile(
    r"^[⏰\s]+(?P<start>\d+)\s*[-–—]\s*(?P<end>\d+)\s+(?P<title>.+)$",
    re.IGNORECASE,
)

LESSON_SECTION_END_MARKERS = (
    "整个10课系统完成后的能力",
    "强化循环微故事使用方式",
    "Appendix A",
    "Appendix B",
)
# Lesson content header: "🌿 Lesson 1 – Hello..." or "Lesson 1: Greetings"
LESSON_CONTENT_PATTERN = re.compile(
    r"^[🌿🌼\s]*lesson\s*(?P<number>\d+)\s*(?:[-–—:]\s*)(?P<title>.+?)"
    r"(?:\s*[（(][^）)]+[)）])?\s*$",
    re.IGNORECASE,
)
# Table-of-contents style ranges like "Lesson 1–2:" are not lesson headers.
LESSON_TOC_PATTERN = re.compile(r"^lesson\s*\d+\s*[-–—]\s*\d+\s*:", re.IGNORECASE)
LESSON_PATTERN = LESSON_CONTENT_PATTERN


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def strip_label_prefix(line: str, labels: tuple[str, ...]) -> str | None:
    """Return text after a known label, or None if line doesn't match."""
    stripped = line.strip()
    for label in labels:
        pattern = re.compile(rf"^{re.escape(label)}\s*[:：\-–—]?\s*(.*)$", re.IGNORECASE)
        match = pattern.match(stripped)
        if match:
            return match.group(1).strip()
    return None


def is_teacher_line(line: str) -> bool:
    return strip_label_prefix(line, TEACHER_LABELS) is not None


def is_student_line(line: str) -> bool:
    return strip_label_prefix(line, STUDENT_LABELS) is not None


def is_keyword_line(line: str) -> bool:
    return strip_label_prefix(line, KEYWORD_LABELS) is not None


def extract_keywords(line: str) -> list[str]:
    payload = strip_label_prefix(line, KEYWORD_LABELS)
    if payload is None:
        return []
    parts = re.split(r"[,，;；/|]", payload)
    return [normalize_whitespace(part) for part in parts if normalize_whitespace(part)]


def extract_student_response_line(line: str) -> str | None:
    stripped = line.strip()
    for label in ("学生必须回答", "Student", "学生"):
        pattern = re.compile(
            rf"^{re.escape(label)}\s*[:：]\s*(.+)$",
            re.IGNORECASE,
        )
        match = pattern.match(stripped)
        if match:
            return match.group(1).strip()
    return None


def extract_demo_english_line(line: str) -> str | None:
    match = DEMO_ENGLISH_PATTERN.match(line.strip())
    if not match:
        return None
    payload = match.group(1).strip()
    if len(re.findall(r"[A-Za-z]", payload)) >= 3:
        return payload
    return None


def is_mostly_chinese(text: str) -> bool:
    chinese = len(re.findall(r"[\u4e00-\u9fff]", text))
    latin = len(re.findall(r"[A-Za-z]", text))
    return chinese >= 4 and chinese > latin


def match_lesson_header(line: str) -> re.Match[str] | None:
    stripped = line.strip()
    if LESSON_TOC_PATTERN.match(stripped):
        return None
    return LESSON_CONTENT_PATTERN.match(stripped)


def score_lesson_header(line: str, paragraphs: list[str], index: int) -> int:
    """Prefer real lesson sections (emoji headers, duration, nearby time blocks)."""
    if LESSON_TOC_PATTERN.match(line.strip()):
        return -1

    score = 0
    stripped = line.strip()
    if stripped.startswith(("🌿", "🌼")):
        score += 100
    if re.search(r"[（(].*小时.*[）)]", line):
        score += 50
    if re.search(r"lesson\s*\d+\s*[-–—]\s", line, re.IGNORECASE):
        score += 30
    if re.search(r"lesson\s*\d+\s*:", line, re.IGNORECASE):
        score -= 25

    for lookahead in range(index + 1, min(index + 20, len(paragraphs))):
        if parse_time_block_header(paragraphs[lookahead]):
            score += 40
            break

    return score


def find_best_lesson_index(paragraphs: list[str], lesson_number: int) -> int | None:
    best_score = -1
    best_index: int | None = None
    for idx, line in enumerate(paragraphs):
        match = match_lesson_header(line)
        if not match or int(match.group("number")) != lesson_number:
            continue
        score = score_lesson_header(line, paragraphs, idx)
        if score > best_score:
            best_score = score
            best_index = idx
    return best_index


def find_next_lesson_index(
    paragraphs: list[str], start_idx: int, lesson_number: int
) -> int:
    candidates: list[tuple[int, int]] = []
    for idx in range(start_idx + 1, len(paragraphs)):
        match = match_lesson_header(paragraphs[idx])
        if not match:
            continue
        number = int(match.group("number"))
        if number <= lesson_number:
            continue
        score = score_lesson_header(paragraphs[idx], paragraphs, idx)
        if score < 0:
            continue
        candidates.append((idx, score))

    if not candidates:
        return len(paragraphs)

    return min(idx for idx, _ in candidates)


def parse_time_block_header(line: str) -> tuple[int, int, str] | None:
    stripped = line.strip()
    for pattern in (
        CHINESE_TIME_BLOCK_PATTERN,
        CHINESE_TIME_BLOCK_NO_MIN_PATTERN,
        TIME_BLOCK_PATTERN,
    ):
        match = pattern.match(stripped)
        if not match:
            continue
        title = (match.group("title") or "").strip()
        return int(match.group("start")), int(match.group("end")), title
    return None


def is_break_line(line: str) -> bool:
    return any(marker in line for marker in SKIP_LINE_MARKERS)


def is_teacher_instruction_line(line: str) -> bool:
    if is_teacher_line(line):
        return True
    if is_student_line(line):
        return False
    if any(marker in line for marker in TEACHER_MARKERS):
        return True
    chinese = len(re.findall(r"[\u4e00-\u9fff]", line))
    latin = len(re.findall(r"[A-Za-z]", line))
    return chinese >= 4 and chinese > latin


def is_english_student_line(line: str) -> bool:
    if is_teacher_instruction_line(line):
        return False
    latin = len(re.findall(r"[A-Za-z]", line))
    chinese = len(re.findall(r"[\u4e00-\u9fff]", line))
    return latin >= 3 and latin >= chinese


def infer_keywords_from_text(*parts: str, limit: int = 5) -> list[str]:
    """Fallback keyword extraction from slide text."""
    text = " ".join(parts).lower()
    tokens = re.findall(r"[a-z\u4e00-\u9fff]{3,}", text)
    seen: set[str] = set()
    keywords: list[str] = []
    for token in tokens:
        if token in seen:
            continue
        seen.add(token)
        keywords.append(token)
        if len(keywords) >= limit:
            break
    return keywords


def infer_image_keywords(*parts: str, limit: int = 3) -> list[str]:
    """Pick concrete nouns from English student text for image search."""
    text = " ".join(parts)
    tokens = re.findall(r"[A-Za-z]{3,}", text)
    keywords: list[str] = []
    seen: set[str] = set()
    for token in tokens:
        lower = token.lower()
        if lower in COMMON_IMAGE_STOPWORDS or lower in seen:
            continue
        seen.add(lower)
        keywords.append(lower)
        if len(keywords) >= limit:
            break
    if keywords:
        return keywords
    return infer_keywords_from_text(*parts, limit=limit)
