from pathlib import Path

from manual_to_slides.integrations.gamma_content import lesson_to_gamma_text
from manual_to_slides.parser.docx_parser import DocxParser


def test_lesson_1_has_fourteen_cards_with_hf_words_on_goals():
    path = Path("data/input/Speaking Course manual 1-50 Common Words (1).docx")
    if not path.exists():
        return
    lesson = DocxParser(path).parse_lesson(1)
    text = lesson_to_gamma_text(lesson)
    cards = [part.strip() for part in text.split("\n\n---\n\n") if part.strip()]
    assert len(cards) == 14
    goals = cards[1]
    assert "the" in goals
    assert "I am ___" in goals
    assert "Break Time" in cards[8]
    micro = cards[10]
    assert "I am in the room." in micro
    assert "You are here with me." in micro
