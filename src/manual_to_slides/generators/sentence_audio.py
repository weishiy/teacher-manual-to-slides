from __future__ import annotations

import asyncio
import hashlib
import re
import shutil
import subprocess
from pathlib import Path

import edge_tts

DEFAULT_SLOW_PLAYBACK_RATE = 0.75
DEFAULT_SLOW_EDGE_RATE = "-25%"

_ICON_PATTERN = re.compile(r"\s*🔊(?:\s*🐢)?|\s*🐢")
_MARKER_PAIR_PATTERN = re.compile(r"([^🔊🐢]+?)\s*🔊\s*🐢")


def slugify_sentence(sentence: str) -> str:
    cleaned = _ICON_PATTERN.sub("", sentence.strip().lower())
    cleaned = re.sub(r"[^\w\s]", "", cleaned)
    cleaned = re.sub(r"\s+", "_", cleaned.strip())
    return cleaned[:60] or "sentence"


def hash_slug(sentence: str) -> str:
    digest = hashlib.sha1(sentence.strip().encode("utf-8")).hexdigest()[:12]
    return f"{slugify_sentence(sentence)}_{digest}"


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
    normalized = text.replace("\n", " ").strip()
    if "|" in normalized:
        pipe_parts = [part.strip() for part in normalized.split("|") if part.strip()]
        if len(pipe_parts) > 1:
            expanded: list[str] = []
            for part in pipe_parts:
                expanded.extend(split_practice_sentences(part))
            return expanded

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


async def generate_sentence_pair_async(
    sentence: str,
    output_dir: Path,
    *,
    voice: str,
    slow_rate: str = DEFAULT_SLOW_EDGE_RATE,
    slug: str | None = None,
) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    key = slug or hash_slug(sentence)
    normal_path = output_dir / f"{key}_normal.mp3"
    slow_path = output_dir / f"{key}_slow.mp3"

    if not normal_path.exists():
        await edge_tts.Communicate(sentence, voice=voice).save(str(normal_path))
    if not slow_path.exists():
        await edge_tts.Communicate(sentence, voice=voice, rate=slow_rate).save(
            str(slow_path)
        )
    return normal_path, slow_path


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
) -> tuple[Path, Path]:
    return asyncio.run(
        generate_sentence_pair_async(
            sentence,
            output_dir,
            voice=voice,
            slow_rate=slow_rate,
            slug=slug,
        )
    )


def normalize_sentence_key(sentence: str) -> str:
    cleaned = _ICON_PATTERN.sub("", sentence.strip())
    cleaned = re.sub(r"^[AB]:\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.rstrip(".?!")
    cleaned = cleaned.replace("’", "'")
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.lower()


def sentence_lookup_keys(sentence: str) -> list[str]:
    stripped = sentence.strip()
    keys = [normalize_sentence_key(stripped)]
    without_prefix = re.sub(r"^[AB]:\s*", "", stripped, flags=re.IGNORECASE)
    if without_prefix != stripped:
        alt = normalize_sentence_key(without_prefix)
        if alt not in keys:
            keys.append(alt)
    return keys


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
    normal, _slow = pair
    slow = ensure_slow_mp3(
        normal,
        slow_cache_dir,
        rate=slow_playback_rate,
    )
    return normal, slow


def find_existing_pair(sentence: str, audio_dir: Path) -> tuple[Path, Path] | None:
    """Match pre-recorded audio by sentence slug, hash slug, or filename prefix."""
    mp3 = find_audio_file(sentence, build_audio_index(audio_dir))
    if mp3:
        slow = mp3.with_name(mp3.name.replace("_normal.", "_slow.", 1))
        if slow.exists() and slow != mp3:
            return mp3, slow
        return mp3, mp3

    slug = slugify_sentence(sentence)
    hashed = hash_slug(sentence)
    for normal_stem, slow_stem in (
        (f"{slug}_normal", f"{slug}_slow"),
        (f"{hashed}_normal", f"{hashed}_slow"),
    ):
        pair = _pair_from_paths(audio_dir, normal_stem, slow_stem)
        if pair:
            return pair

    for normal_path in sorted(audio_dir.glob(f"{slug}*_normal.*")):
        slow_path = normal_path.with_name(
            normal_path.name.replace("_normal.", "_slow.", 1)
        )
        if slow_path.exists():
            return normal_path, slow_path

    return None
