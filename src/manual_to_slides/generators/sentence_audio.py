from __future__ import annotations

import asyncio
import hashlib
import os
import re
import shutil
import subprocess
from pathlib import Path

import edge_tts
import requests

DEFAULT_SLOW_PLAYBACK_RATE = 0.75
DEFAULT_SLOW_EDGE_RATE = "-25%"
DEFAULT_ELEVENLABS_MODEL = "eleven_multilingual_v2"

_ICON_PATTERN = re.compile(r"\s*🔊(?:\s*🐢)?|\s*🐢")
_MARKER_PAIR_PATTERN = re.compile(r"([^🔊🐢]+?)\s*🔊\s*🐢")
_DIALOGUE_PREFIX = re.compile(r"^\s*([A-Z])\s*:\s*", re.IGNORECASE)
_DIALOGUE_SPLIT = re.compile(r"(?=(?:^|\s)[A-Z]\s*:\s*)", re.IGNORECASE)


def dialogue_speaker(sentence: str) -> str | None:
    """Return ``A`` / ``B`` / … when the sentence starts with a dialogue label."""
    match = _DIALOGUE_PREFIX.match(sentence.strip())
    return match.group(1).upper() if match else None


def strip_dialogue_prefix(sentence: str) -> str:
    """Drop leading dialogue labels like ``A:`` / ``B:`` before audio lookup or TTS."""
    return _DIALOGUE_PREFIX.sub("", sentence.strip()).strip()


def spoken_sentence(sentence: str) -> str:
    """Normalize slide text to the words that should be spoken in audio."""
    cleaned = _ICON_PATTERN.sub("", sentence.strip())
    return strip_dialogue_prefix(cleaned)


def slugify_sentence(sentence: str) -> str:
    cleaned = _ICON_PATTERN.sub("", sentence.strip().lower())
    cleaned = re.sub(r"[^\w\s]", "", cleaned)
    cleaned = re.sub(r"\s+", "_", cleaned.strip())
    return cleaned[:60] or "sentence"


def hash_slug(sentence: str) -> str:
    digest = hashlib.sha1(sentence.strip().encode("utf-8")).hexdigest()[:12]
    return f"{slugify_sentence(sentence)}_{digest}"


def audio_cache_slug(sentence: str) -> str:
    """Stable filename slug; includes speaker letter for ``A:`` / ``B:`` dialogue."""
    spoken = spoken_sentence(sentence)
    speaker = dialogue_speaker(sentence)
    if speaker and spoken:
        return hash_slug(f"{speaker}:{spoken}")
    return hash_slug(spoken or sentence)


def extract_sentences_with_markers(text: str) -> list[str]:
    """Return practice sentences that are followed by 🔊 🐢 markers."""
    stripped = text.strip()
    if not stripped or ("🔊" not in stripped and "🐢" not in stripped):
        return []

    sentences: list[str] = []
    for match in _MARKER_PAIR_PATTERN.finditer(stripped):
        sentence = match.group(1).strip()
        if sentence and sentence not in sentences:
            sentences.append(sentence)
    return sentences


def split_practice_sentences(text: str) -> list[str]:
    """Split shape text into individual practice sentences for audio lookup."""
    normalized = _ICON_PATTERN.sub("", text.replace("\n", " ").strip())
    if not normalized:
        return []

    if "|" in normalized:
        pipe_parts = [part.strip() for part in normalized.split("|") if part.strip()]
        if len(pipe_parts) > 1:
            expanded: list[str] = []
            for part in pipe_parts:
                expanded.extend(split_practice_sentences(part))
            return expanded

    if dialogue_speaker(normalized) or re.search(r"\s[A-Z]\s*:\s*", normalized):
        parts = [
            part.strip()
            for part in _DIALOGUE_SPLIT.split(normalized)
            if part.strip() and re.search(r"[A-Za-z]", part)
        ]
        if len(parts) > 1:
            return parts

    parts = re.findall(r"[^.!?]+[.!?]?", normalized)
    parts = [
        part.strip()
        for part in parts
        if part.strip() and re.search(r"[A-Za-z]", part)
    ]
    if len(parts) > 1:
        return parts
    if parts:
        return [parts[0]]
    return [normalized] if normalized else []


def expand_marked_sentences(text: str) -> list[str]:
    """Split marked shape text into individual sentences for audio lookup."""
    chunks = extract_sentences_with_markers(text)
    if not chunks:
        return []

    expanded: list[str] = []
    for chunk in chunks:
        parts = split_practice_sentences(chunk)
        if parts:
            expanded.extend(parts)
        else:
            expanded.append(chunk.strip())
    return expanded


def strip_audio_markers_from_text(text: str) -> str:
    return _MARKER_PAIR_PATTERN.sub(r"\1", text)


def tts_provider() -> str:
    """Return ``elevenlabs`` when configured, otherwise ``edge``."""
    explicit = os.getenv("TTS_PROVIDER", "").strip().lower()
    if explicit in {"elevenlabs", "edge"}:
        return explicit
    if os.getenv("ELEVENLABS_API_KEY", "").strip():
        return "elevenlabs"
    return "edge"


def default_tts_voice() -> str:
    if tts_provider() == "elevenlabs":
        voice_id = os.getenv("ELEVENLABS_VOICE_ID", "").strip()
        if not voice_id:
            raise ValueError(
                "ELEVENLABS_VOICE_ID is required when using ElevenLabs. "
                "Copy a voice ID from https://elevenlabs.io/app/voice-library"
            )
        return voice_id
    return os.getenv("TTS_VOICE", "en-US-AriaNeural")


_DIALOGUE_VOICE_KEYS = {
    "A": "ELEVENLABS_VOICE_ID_NZ_A",
    "B": "ELEVENLABS_VOICE_ID_NZ_B",
}


def voice_for_sentence(sentence: str, *, default_voice: str | None = None) -> str:
    """Pick TTS voice; ``A:`` / ``B:`` use NZ male/female voices when configured."""
    fallback = default_voice or default_tts_voice()
    speaker = dialogue_speaker(sentence)
    if not speaker:
        return fallback

    if tts_provider() == "elevenlabs":
        env_key = _DIALOGUE_VOICE_KEYS.get(speaker)
        if env_key:
            named = os.getenv(env_key, "").strip()
            if named:
                return named
        legacy = os.getenv(f"ELEVENLABS_VOICE_ID_{speaker}", "").strip()
        if legacy:
            return legacy

    named_edge = os.getenv(f"TTS_VOICE_{speaker}", "").strip()
    if named_edge:
        return named_edge

    return fallback


def generate_elevenlabs_mp3(
    sentence: str,
    output_path: Path,
    *,
    api_key: str | None = None,
    voice_id: str | None = None,
    model_id: str | None = None,
) -> None:
    key = (api_key or os.getenv("ELEVENLABS_API_KEY", "")).strip()
    if not key:
        raise ValueError("ELEVENLABS_API_KEY is not set.")
    voice = (voice_id or os.getenv("ELEVENLABS_VOICE_ID", "")).strip()
    if not voice:
        raise ValueError("ELEVENLABS_VOICE_ID is not set.")
    model = (model_id or os.getenv("ELEVENLABS_MODEL_ID", DEFAULT_ELEVENLABS_MODEL)).strip()
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice}"
    response = requests.post(
        url,
        headers={
            "xi-api-key": key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
        json={"text": sentence, "model_id": model},
        timeout=120,
    )
    response.raise_for_status()
    output_path.write_bytes(response.content)


async def generate_normal_mp3_async(
    sentence: str,
    output_path: Path,
    *,
    voice: str,
    slow_rate: str = DEFAULT_SLOW_EDGE_RATE,
) -> None:
    if tts_provider() == "elevenlabs":
        generate_elevenlabs_mp3(sentence, output_path, voice_id=voice)
        return
    await edge_tts.Communicate(sentence, voice=voice).save(str(output_path))


def publish_lesson_slow_mp3(
    normal_path: Path,
    slow_source: Path,
    *,
    slow_path: Path | None = None,
) -> Path:
    """Write a lesson-folder ``*_slow.mp3`` beside the normal clip."""
    dest = slow_path or normal_path.with_name(
        normal_path.name.replace("_normal.", "_slow.", 1)
    )
    if slow_source.resolve() == normal_path.resolve():
        return slow_source
    if not dest.exists() or dest.stat().st_mtime < slow_source.stat().st_mtime:
        shutil.copy2(slow_source, dest)
    return dest


def finalize_audio_pair(
    normal_path: Path,
    *,
    key: str,
    slow_cache_dir: Path,
    slow_playback_rate: float = DEFAULT_SLOW_PLAYBACK_RATE,
) -> tuple[Path, Path]:
    slow_cached = ensure_slow_mp3(
        normal_path,
        slow_cache_dir,
        rate=slow_playback_rate,
    )
    slow_path = publish_lesson_slow_mp3(
        normal_path,
        slow_cached,
        slow_path=normal_path.parent / f"{key}_slow.mp3",
    )
    return normal_path, slow_path


async def generate_sentence_pair_async(
    sentence: str,
    output_dir: Path,
    *,
    voice: str,
    slow_rate: str = DEFAULT_SLOW_EDGE_RATE,
    slug: str | None = None,
    slow_cache_dir: Path | None = None,
    slow_playback_rate: float = DEFAULT_SLOW_PLAYBACK_RATE,
) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    key = slug or hash_slug(sentence)
    normal_path = output_dir / f"{key}_normal.mp3"

    if not normal_path.exists():
        await generate_normal_mp3_async(sentence, normal_path, voice=voice, slow_rate=slow_rate)

    cache_dir = slow_cache_dir or (output_dir / "_slow_cache")
    return finalize_audio_pair(
        normal_path,
        key=key,
        slow_cache_dir=cache_dir,
        slow_playback_rate=slow_playback_rate,
    )


def edge_rate_for_playback(rate: float) -> str:
    """Convert playback multiplier (e.g. 0.75) to edge-tts rate string (e.g. -25%)."""
    pct = int(round((rate - 1.0) * 100))
    return f"{pct:+d}%"


def _atempo_filter(rate: float) -> str:
    """Build ffmpeg atempo filter chain (each atempo node supports 0.5–2.0)."""
    if rate <= 0:
        raise ValueError(f"playback rate must be positive, got {rate}")
    filters: list[str] = []
    remaining = rate
    while remaining < 0.5:
        filters.append("atempo=0.5")
        remaining /= 0.5
    while remaining > 2.0:
        filters.append("atempo=2.0")
        remaining /= 2.0
    filters.append(f"atempo={remaining:.6f}".rstrip("0").rstrip("."))
    return ",".join(filters)


def _ffmpeg_executable() -> str | None:
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return None


def ensure_slow_mp3(
    source: Path,
    cache_dir: Path,
    *,
    rate: float = DEFAULT_SLOW_PLAYBACK_RATE,
) -> Path:
    """Return a cached MP3 slowed to ``rate`` (default 0.75×) via ffmpeg."""
    if rate >= 0.999:
        return source
    source = source.resolve()
    cache_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha1(f"{source}:{rate}".encode()).hexdigest()[:12]
    dest = cache_dir / f"{source.stem}_{digest}_{rate:.2f}x.mp3"
    if dest.exists() and dest.stat().st_mtime >= source.stat().st_mtime:
        return dest

    ffmpeg = _ffmpeg_executable()
    if not ffmpeg:
        return source

    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(source),
        "-filter:a",
        _atempo_filter(rate),
        "-codec:a",
        "libmp3lame",
        "-q:a",
        "4",
        str(dest),
    ]
    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=120)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
        dest.unlink(missing_ok=True)
        return source
    return dest


def generate_sentence_pair(
    sentence: str,
    output_dir: Path,
    *,
    voice: str,
    slow_rate: str = DEFAULT_SLOW_EDGE_RATE,
    slug: str | None = None,
    slow_cache_dir: Path | None = None,
    slow_playback_rate: float = DEFAULT_SLOW_PLAYBACK_RATE,
) -> tuple[Path, Path]:
    return asyncio.run(
        generate_sentence_pair_async(
            sentence,
            output_dir,
            voice=voice,
            slow_rate=slow_rate,
            slug=slug,
            slow_cache_dir=slow_cache_dir,
            slow_playback_rate=slow_playback_rate,
        )
    )


def normalize_sentence_key(sentence: str) -> str:
    cleaned = spoken_sentence(sentence)
    cleaned = cleaned.rstrip(".?!")
    cleaned = cleaned.replace("’", "'")
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.lower()


def sentence_lookup_keys(sentence: str) -> list[str]:
    stripped = spoken_sentence(sentence)
    return [normalize_sentence_key(stripped)] if stripped else []


def lesson_audio_dir(audio_root: Path, lesson_number: int) -> Path:
    for name in (f"Lesson {lesson_number}", f"lesson_{lesson_number}"):
        path = audio_root / name
        if path.is_dir():
            return path
    return audio_root / f"Lesson {lesson_number}"


def build_audio_index(lesson_dir: Path) -> dict[str, Path]:
    if not lesson_dir.is_dir():
        return {}
    index: dict[str, Path] = {}
    for path in sorted(lesson_dir.iterdir()):
        if path.suffix.lower() not in _AUDIO_EXTENSIONS:
            continue
        stem = path.stem
        if stem.endswith("_slow"):
            continue
        if stem.endswith("_normal"):
            stem = stem[: -len("_normal")]
        index[normalize_sentence_key(stem.replace("_", " "))] = path
        index[normalize_sentence_key(stem)] = path
    return index


def find_audio_file(sentence: str, audio_index: dict[str, Path]) -> Path | None:
    for key in sentence_lookup_keys(sentence):
        if key in audio_index:
            return audio_index[key]
    return None


_AUDIO_EXTENSIONS = (".mp3", ".m4a", ".wav")


def _pair_from_paths(directory: Path, normal_stem: str, slow_stem: str) -> tuple[Path, Path] | None:
    for ext in _AUDIO_EXTENSIONS:
        normal = directory / f"{normal_stem}{ext}"
        slow = directory / f"{slow_stem}{ext}"
        if normal.exists() and slow.exists():
            return normal, slow
    return None


def resolve_audio_pair(
    sentence: str,
    audio_dir: Path,
    *,
    slow_cache_dir: Path,
    slow_playback_rate: float = DEFAULT_SLOW_PLAYBACK_RATE,
) -> tuple[Path, Path] | None:
    """Resolve normal/slow MP3 paths; slow is always derived at ``slow_playback_rate``."""
    pair = find_existing_pair(sentence, audio_dir)
    if pair is None:
        return None
    normal, slow = pair
    if slow.resolve() != normal.resolve() and slow.name.endswith("_slow.mp3"):
        return normal, slow
    cache_dir = slow_cache_dir
    key = audio_cache_slug(sentence)
    return finalize_audio_pair(
        normal,
        key=key,
        slow_cache_dir=cache_dir,
        slow_playback_rate=slow_playback_rate,
    )


def find_existing_pair(sentence: str, audio_dir: Path) -> tuple[Path, Path] | None:
    """Match pre-recorded audio by sentence slug or hash slug."""
    spoken = spoken_sentence(sentence)
    if not spoken:
        return None

    slug = slugify_sentence(spoken)
    hashed = audio_cache_slug(sentence)
    legacy_hashed = hash_slug(spoken)
    for normal_stem, slow_stem in (
        (f"{hashed}_normal", f"{hashed}_slow"),
        (f"{legacy_hashed}_normal", f"{legacy_hashed}_slow"),
        (f"{slug}_normal", f"{slug}_slow"),
    ):
        pair = _pair_from_paths(audio_dir, normal_stem, slow_stem)
        if pair:
            return pair

    if dialogue_speaker(sentence):
        return None

    mp3 = find_audio_file(spoken, build_audio_index(audio_dir))
    if mp3:
        slow = mp3.with_name(mp3.name.replace("_normal.", "_slow.", 1))
        if slow.exists() and slow != mp3:
            return mp3, slow
        if "_normal." in mp3.name.lower():
            return None
        return mp3, mp3

    return None
