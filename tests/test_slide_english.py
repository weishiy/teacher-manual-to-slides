from manual_to_slides.generators.slide_format import is_slide_english_sentence, strip_audio_markers


def test_strip_audio_markers():
    assert strip_audio_markers("I am here. [ 🔊 normal ] [ 🐢 slower ]") == "I am here."


def test_is_slide_english_sentence_rejects_chinese_header():
    assert not is_slide_english_sentence("⏰ 0–5分钟 安全开场")
    assert is_slide_english_sentence("I am here.")
