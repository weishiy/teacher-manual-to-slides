from __future__ import annotations

from pathlib import Path

from manual_to_slides.generators.sentence_audio import (
    extract_sentences_with_markers,
    find_existing_pair,
    hash_slug,
    slugify_sentence,
    strip_audio_markers_from_text,
)


def test_extract_sentences_with_markers_single_line():
    text = "I am here. 🔊 🐢"
    assert extract_sentences_with_markers(text) == ["I am here."]


def test_extract_sentences_with_markers_multiline():
    text = "I am here. 🔊 🐢\nYou are here. 🔊 🐢"
    assert extract_sentences_with_markers(text) == ["I am here.", "You are here."]


def test_extract_sentences_with_markers_deduplicates():
    text = "Hello. 🔊 🐢\nHello. 🔊 🐢"
    assert extract_sentences_with_markers(text) == ["Hello."]


def test_extract_sentences_with_markers_requires_both_icons():
    assert extract_sentences_with_markers("I am here. 🔊") == []
    assert extract_sentences_with_markers("plain sentence") == []


def test_strip_audio_markers_from_text():
    text = "A: What? 🔊 🐢\nB: This. 🔊 🐢"
    assert strip_audio_markers_from_text(text) == "A: What?\nB: This."


def test_slugify_sentence():
    assert slugify_sentence("I am here.") == "i_am_here"
    assert slugify_sentence("  Tea or water?  ") == "tea_or_water"


def test_hash_slug_is_stable():
    sentence = "This is a pen."
    assert hash_slug(sentence) == hash_slug(sentence)
    assert hash_slug(sentence).startswith("this_is_a_pen_")


def test_find_audio_file_by_lesson_folder(tmp_path: Path):
    lesson_dir = tmp_path / "Lesson 1"
    lesson_dir.mkdir()
    mp3 = lesson_dir / "I am here.mp3"
    mp3.write_bytes(b"mp3")

    from manual_to_slides.generators.sentence_audio import (
        build_audio_index,
        find_audio_file,
        normalize_sentence_key,
    )

    index = build_audio_index(lesson_dir)
    assert normalize_sentence_key("I am here.") == "i am here"
    found = find_audio_file("I am here.", index)
    assert found == mp3

    pair = find_existing_pair("I am here.", lesson_dir)
    assert pair == (mp3, mp3)


def test_find_audio_file_strips_dialogue_prefix(tmp_path: Path):
    lesson_dir = tmp_path / "Lesson 1"
    lesson_dir.mkdir()
    mp3 = lesson_dir / "This is a pen.mp3"
    mp3.write_bytes(b"mp3")

    from manual_to_slides.generators.sentence_audio import build_audio_index, find_audio_file

    index = build_audio_index(lesson_dir)
    assert find_audio_file("B:This is a pen.", index) == mp3


def test_expand_marked_sentences_splits_multi_sentence_shape():
    from manual_to_slides.generators.sentence_audio import expand_marked_sentences

    text = "I am here. You are here. We are here. 🔊 🐢"
    assert expand_marked_sentences(text) == [
        "I am here.",
        "You are here.",
        "We are here.",
    ]


def test_split_practice_sentences_handles_pipes_and_dialogue():
    from manual_to_slides.generators.sentence_audio import split_practice_sentences

    assert split_practice_sentences("I am here. You are here.") == [
        "I am here.",
        "You are here.",
    ]
    assert split_practice_sentences("How do we go? | We go by bus.") == [
        "How do we go?",
        "We go by bus.",
    ]
    assert split_practice_sentences("B:This is a pen.") == ["B:This is a pen."]
    assert split_practice_sentences("A: What is this? B: Tea or Water.") == [
        "A: What is this?",
        "B: Tea or Water.",
    ]


def test_spoken_sentence_strips_dialogue_prefix():
    from manual_to_slides.generators.sentence_audio import spoken_sentence

    assert spoken_sentence("A: What is this?") == "What is this?"
    assert spoken_sentence("B:Tea or Water.") == "Tea or Water."


def test_find_existing_pair_by_slug(tmp_path: Path):
    sentence = "I am here."
    slug = slugify_sentence(sentence)
    normal = tmp_path / f"{slug}_normal.mp3"
    slow = tmp_path / f"{slug}_slow.mp3"
    normal.write_bytes(b"mp3")
    slow.write_bytes(b"mp3")

    pair = find_existing_pair(sentence, tmp_path)
    assert pair == (normal, slow)


def test_find_existing_pair_by_hash_slug(tmp_path: Path):
    sentence = "I am here."
    slug = hash_slug(sentence)
    normal = tmp_path / f"{slug}_normal.mp3"
    slow = tmp_path / f"{slug}_slow.mp3"
    normal.write_bytes(b"mp3")
    slow.write_bytes(b"mp3")

    pair = find_existing_pair(sentence, tmp_path)
    assert pair == (normal, slow)


def test_edge_rate_for_playback():
    from manual_to_slides.generators.sentence_audio import edge_rate_for_playback

    assert edge_rate_for_playback(0.75) == "-25%"
    assert edge_rate_for_playback(1.0) == "+0%"


def test_atempo_filter():
    from manual_to_slides.generators.sentence_audio import _atempo_filter

    assert _atempo_filter(0.75) == "atempo=0.75"


def test_tts_provider(monkeypatch):
    from manual_to_slides.generators.sentence_audio import default_tts_voice, tts_provider

    monkeypatch.delenv("TTS_PROVIDER", raising=False)
    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    assert tts_provider() == "edge"

    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-key")
    monkeypatch.setenv("ELEVENLABS_VOICE_ID", "voice123")
    assert tts_provider() == "elevenlabs"
    assert default_tts_voice() == "voice123"

    monkeypatch.setenv("TTS_PROVIDER", "edge")
    assert tts_provider() == "edge"


def test_voice_for_sentence_dialogue(monkeypatch):
    from manual_to_slides.generators.sentence_audio import voice_for_sentence

    monkeypatch.setenv("TTS_PROVIDER", "elevenlabs")
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-key")
    monkeypatch.setenv("ELEVENLABS_VOICE_ID", "default-voice")
    monkeypatch.setenv("ELEVENLABS_VOICE_ID_NZ_A", "nz-a")
    monkeypatch.setenv("ELEVENLABS_VOICE_ID_NZ_B", "nz-b")

    assert voice_for_sentence("Hello.") == "default-voice"
    assert voice_for_sentence("A: What is this?") == "nz-a"
    assert voice_for_sentence("B: Tea or water.") == "nz-b"


def test_audio_cache_slug_includes_speaker():
    from manual_to_slides.generators.sentence_audio import audio_cache_slug, hash_slug

    spoken = "What is this?"
    assert audio_cache_slug(f"A: {spoken}") != hash_slug(spoken)
    assert audio_cache_slug("Hello.") == hash_slug("Hello.")


def test_generate_elevenlabs_mp3(tmp_path: Path, monkeypatch):
    from manual_to_slides.generators.sentence_audio import generate_elevenlabs_mp3

    class FakeResponse:
        content = b"fake-mp3"

        @staticmethod
        def raise_for_status():
            return None

    captured: dict = {}

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured["kwargs"] = kwargs
        return FakeResponse()

    monkeypatch.setattr(
        "manual_to_slides.generators.sentence_audio.requests.post",
        fake_post,
    )

    out = tmp_path / "hello.mp3"
    generate_elevenlabs_mp3(
        "Hello.",
        out,
        api_key="key123",
        voice_id="voice456",
        model_id="eleven_turbo_v2",
    )
    assert out.read_bytes() == b"fake-mp3"
    assert captured["url"].endswith("/voice456")
    assert captured["kwargs"]["headers"]["xi-api-key"] == "key123"
    assert captured["kwargs"]["json"] == {"text": "Hello.", "model_id": "eleven_turbo_v2"}


def test_resolve_audio_pair_uses_slow_cache(tmp_path: Path, monkeypatch):
    from manual_to_slides.generators.sentence_audio import resolve_audio_pair

    lesson_dir = tmp_path / "Lesson 1"
    lesson_dir.mkdir()
    mp3 = lesson_dir / "I am here.mp3"
    mp3.write_bytes(b"mp3")
    cache_dir = tmp_path / "_slow_cache"
    cached = cache_dir / "slow.mp3"
    cached.parent.mkdir(parents=True)
    cached.write_bytes(b"slow")

    monkeypatch.setattr(
        "manual_to_slides.generators.sentence_audio.ensure_slow_mp3",
        lambda source, cache, rate=0.75: cached,
    )

    pair = resolve_audio_pair(
        "I am here.",
        lesson_dir,
        slow_cache_dir=cache_dir,
        slow_playback_rate=0.75,
    )
    assert pair is not None
    normal, slow = pair
    assert normal == mp3
    assert slow.name.endswith("_slow.mp3")
    assert slow.read_bytes() == b"slow"
