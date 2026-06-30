from __future__ import annotations

import os
import re
import shutil
import zipfile
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.util import Emu, Inches

from manual_to_slides.generators.audio_icon_assets import ensure_emoji_posters
from manual_to_slides.generators.pptx_slide_text import (
    _apply_text_frame_rules,
    _MIN_TEXT_FONT_PT,
    _shape_is_marker_only,
    _shape_needs_marker_line,
    apply_lesson_slide_enhancements,
)
from manual_to_slides.generators.sentence_audio import (
    DEFAULT_SLOW_PLAYBACK_RATE,
    edge_rate_for_playback,
    ensure_slow_mp3,
    expand_marked_sentences,
    find_existing_pair,
    generate_sentence_pair,
    hash_slug,
    lesson_audio_dir,
    resolve_audio_pair,
    split_practice_sentences,
    strip_audio_markers_from_text,
)

DEFAULT_POSTER = (
    Path(__file__).resolve().parents[3] / "data" / "assets" / "speaker_icon.png"
)
AUDIO_ICON = Inches(0.34)
ICON_GAP = Inches(0.05)
PAIR_GAP = Inches(0.42)


def _count_zip_mp3(path: Path) -> int:
    with zipfile.ZipFile(path) as archive:
        return sum(
            1
            for name in archive.namelist()
            if name.startswith("ppt/media/") and name.lower().endswith(".mp3")
        )


def _find_cache_pptx(output_dir: Path, lesson_number: int) -> Path | None:
    cache_dir = output_dir / "_original_cache"
    if not cache_dir.is_dir():
        return None
    matches = sorted(cache_dir.glob(f"lesson_{lesson_number}_*.pptx"))
    return matches[0] if matches else None


def _probe_media_insert(path: Path, mp3_path: Path, poster: Path) -> bool:
    """Return True when add_movie fails because the package media index is corrupt."""
    probe_path = path.with_suffix(".media-probe.pptx")
    shutil.copy2(path, probe_path)
    try:
        presentation = Presentation(str(probe_path))
        slide_index = 1 if len(presentation.slides) > 1 else 0
        slide = presentation.slides[slide_index]
        slide.shapes.add_movie(
            str(mp3_path),
            Inches(8),
            Inches(1),
            AUDIO_ICON,
            AUDIO_ICON,
            poster_frame_image=str(poster),
            mime_type="audio/mp3",
        )
        return False
    except AttributeError:
        return True
    finally:
        probe_path.unlink(missing_ok=True)


def _media_insertion_blocked(path: Path, *, mp3_path: Path, poster: Path) -> bool:
    zip_mp3 = _count_zip_mp3(path)
    if zip_mp3 == 0:
        return False
    if count_embedded_media(path) == 0:
        return True
    return _probe_media_insert(path, mp3_path, poster)


def _reset_pptx_from_cache(target: Path, cache: Path) -> None:
    shutil.copy2(cache, target)
    apply_lesson_slide_enhancements(target)


def _sample_mp3(lesson_dir: Path) -> Path | None:
    if not lesson_dir.is_dir():
        return None
    matches = sorted(lesson_dir.glob("*.mp3"))
    return matches[0] if matches else None


def _poster_paths(
    custom: Path | None,
    *,
    use_emoji_icons: bool,
) -> tuple[Path, Path]:
    if use_emoji_icons:
        return ensure_emoji_posters()
    if custom and custom.exists():
        return custom, custom
    bundled = DEFAULT_POSTER
    if bundled.exists():
        return bundled, bundled
    raise FileNotFoundError(
        "Speaker icon not found. Place data/assets/speaker_icon.png or pass --audio-poster."
    )


def _remove_inline_markers_from_shape(
    shape,
    *,
    min_text_pt: float = _MIN_TEXT_FONT_PT,
) -> None:
    if not hasattr(shape, "text_frame"):
        return
    cleaned = strip_audio_markers_from_text(shape.text)
    for icon in ("🔊", "🐢"):
        cleaned = cleaned.replace(icon, "")
    cleaned = re.sub(r"[ \t\xa0]+", " ", cleaned)
    cleaned = re.sub(r" *\n *", "\n", cleaned).strip()
    if cleaned != shape.text.strip():
        shape.text_frame.text = cleaned
        _apply_text_frame_rules(shape.text_frame, min_text_pt=min_text_pt)


def _poster_path(custom: Path | None) -> Path:
    normal, _ = _poster_paths(custom, use_emoji_icons=False)
    return normal


def _iter_text_shapes(shapes):
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from _iter_text_shapes(shape.shapes)
            continue
        if hasattr(shape, "text_frame"):
            yield shape


def _audio_zone(shape) -> tuple[Emu, Emu, Emu, Emu]:
    left = shape.left + shape.width - (AUDIO_ICON * 2 + ICON_GAP + Inches(0.1))
    top = shape.top
    right = shape.left + shape.width + Inches(0.2)
    bottom = shape.top + PAIR_GAP * 8
    return left, top, right, bottom


def _shape_audio_count(slide, shape) -> int:
    left, top, right, bottom = _audio_zone(shape)
    count = 0
    for candidate in slide.shapes:
        if getattr(candidate, "media_type", None) is None:
            continue
        if left <= candidate.left <= right and top <= candidate.top <= bottom:
            count += 1
    return count


def _shape_audio_start_row(slide, shape) -> int:
    return _shape_audio_count(slide, shape) // 2


def _resolve_pair(
    sentence: str,
    *,
    lesson_dir: Path,
    slow_cache_dir: Path,
    voice: str,
    slow_rate: str,
    slow_playback_rate: float,
    use_tts: bool,
) -> tuple[Path, Path] | None:
    if use_tts:
        pair = find_existing_pair(sentence, lesson_dir)
        if pair:
            normal, _slow = pair
            slow = ensure_slow_mp3(
                normal, slow_cache_dir, rate=slow_playback_rate
            )
            return normal, slow
    else:
        pair = resolve_audio_pair(
            sentence,
            lesson_dir,
            slow_cache_dir=slow_cache_dir,
            slow_playback_rate=slow_playback_rate,
        )
        if pair:
            return pair

    if not use_tts:
        return None
    normal, _slow = generate_sentence_pair(
        sentence,
        lesson_dir,
        voice=voice,
        slow_rate=slow_rate,
        slug=hash_slug(sentence),
    )
    slow = ensure_slow_mp3(normal, slow_cache_dir, rate=slow_playback_rate)
    return normal, slow


def _add_audio_icon(slide, mp3_path: Path, *, left: Emu, top: Emu, poster: Path):
    return slide.shapes.add_movie(
        str(mp3_path),
        left,
        top,
        AUDIO_ICON,
        AUDIO_ICON,
        poster_frame_image=str(poster),
        mime_type="audio/mp3",
    )


def _insert_shape_audio(
    slide,
    shape,
    sentences: list[str],
    *,
    lesson_dir: Path,
    slow_cache_dir: Path,
    voice: str,
    slow_rate: str,
    slow_playback_rate: float,
    normal_poster: Path,
    slow_poster: Path,
    use_tts: bool,
    missing: list[str],
    strip_markers: bool,
    start_row: int = 0,
) -> int:
    if not sentences:
        return 0

    added = 0
    base_left = shape.left + shape.width - (AUDIO_ICON * 2 + ICON_GAP)
    base_top = shape.top
    row = start_row

    for sentence in sentences:
        pair = _resolve_pair(
            sentence,
            lesson_dir=lesson_dir,
            slow_cache_dir=slow_cache_dir,
            voice=voice,
            slow_rate=slow_rate,
            slow_playback_rate=slow_playback_rate,
            use_tts=use_tts,
        )
        if pair is None:
            missing.append(sentence)
            continue
        normal, slow = pair
        top = base_top + PAIR_GAP * row
        _add_audio_icon(slide, normal, left=base_left, top=top, poster=normal_poster)
        _add_audio_icon(
            slide,
            slow,
            left=base_left + AUDIO_ICON + ICON_GAP,
            top=top,
            poster=slow_poster,
        )
        added += 2
        row += 1

    if added and strip_markers:
        _remove_inline_markers_from_shape(shape)
    return added


def _sentences_for_shape(shape, all_shapes) -> list[str]:
    text = shape.text.strip()
    if not text or _shape_is_marker_only(text):
        return []

    inline = expand_marked_sentences(text)
    if inline:
        return [sentence for sentence in inline if _shape_needs_marker_line(sentence)]

    if "🔊" in text or "🐢" in text:
        return []

    if not _shape_needs_marker_line(text):
        return []

    return split_practice_sentences(text)


def insert_pptx_audio(
    pptx_path: str | Path,
    audio_dir: str | Path,
    *,
    voice: str | None = None,
    slow_playback_rate: float = DEFAULT_SLOW_PLAYBACK_RATE,
    slow_rate: str | None = None,
    poster_path: str | Path | None = None,
    use_tts: bool = True,
    use_emoji_icons: bool = True,
    strip_markers: bool = True,
    skip_existing: bool = True,
    output_path: str | Path | None = None,
) -> tuple[Path, int]:
    """Embed normal/slow MP3 icons for each marked sentence on middle slides."""
    source = Path(pptx_path)
    target = Path(output_path) if output_path else source
    audio_dir = Path(audio_dir)
    audio_dir.mkdir(parents=True, exist_ok=True)
    slow_cache_dir = audio_dir / "_slow_cache"
    if slow_rate is None:
        slow_rate = edge_rate_for_playback(slow_playback_rate)
    normal_poster, slow_poster = _poster_paths(
        Path(poster_path) if poster_path else None,
        use_emoji_icons=use_emoji_icons and poster_path is None,
    )
    voice = voice or os.getenv("TTS_VOICE", "en-US-AriaNeural")

    lesson_match = re.search(
        r"(?:lesson_(\d+)_|Lesson\s+(\d+)\s)", source.name, re.IGNORECASE
    )
    lesson_number = int(lesson_match.group(1) or lesson_match.group(2)) if lesson_match else 0
    lesson_dir = lesson_audio_dir(audio_dir, lesson_number) if lesson_number else audio_dir
    sample_mp3 = _sample_mp3(lesson_dir)
    if sample_mp3 and _media_insertion_blocked(
        source, mp3_path=sample_mp3, poster=normal_poster
    ):
        cache = _find_cache_pptx(source.parent, lesson_number) if lesson_number else None
        if cache:
            print(
                f"  Resetting corrupt media package from cache: {source.name}",
                file=__import__("sys").stderr,
            )
            _reset_pptx_from_cache(source, cache)
        else:
            print(
                f"  Warning: {source.name} has corrupt embedded media and no cache copy.",
                file=__import__("sys").stderr,
            )

    apply_lesson_slide_enhancements(source)
    presentation = Presentation(str(source))
    last_index = len(presentation.slides) - 1
    total_added = 0

    missing: list[str] = []

    for index, slide in enumerate(presentation.slides):
        if index == 0 or index == last_index:
            continue
        shapes = list(_iter_text_shapes(slide.shapes))
        for shape in shapes:
            sentences = _sentences_for_shape(shape, shapes)
            if not sentences:
                continue
            if skip_existing:
                existing = _shape_audio_count(slide, shape)
                expected = len(sentences) * 2
                if existing >= expected:
                    continue
                start_row = _shape_audio_start_row(slide, shape)
                sentences = sentences[start_row:]
            else:
                start_row = 0
            total_added += _insert_shape_audio(
                slide,
                shape,
                sentences,
                lesson_dir=lesson_dir,
                slow_cache_dir=slow_cache_dir,
                voice=voice,
                slow_rate=slow_rate,
                slow_playback_rate=slow_playback_rate,
                normal_poster=normal_poster,
                slow_poster=slow_poster,
                use_tts=use_tts,
                missing=missing,
                strip_markers=strip_markers,
                start_row=start_row,
            )

    presentation.save(str(target))
    if missing:
        unique_missing = sorted(set(missing))
        print(
            f"  Warning: {len(unique_missing)} sentence(s) had no MP3 in {lesson_dir}:",
            file=__import__("sys").stderr,
        )
        for sentence in unique_missing[:8]:
            print(f"    - {sentence}", file=__import__("sys").stderr)
        if len(unique_missing) > 8:
            print(f"    ... and {len(unique_missing) - 8} more", file=__import__("sys").stderr)

    return target, total_added


def find_lesson_pptx(output_dir: Path, lesson_number: int) -> Path | None:
    matches = sorted(output_dir.glob(f"lesson_{lesson_number}_*.pptx"))
    if matches:
        return matches[0]
    alt = sorted(output_dir.glob(f"Lesson {lesson_number} *.pptx"))
    return alt[0] if alt else None


def ensure_lesson_pptx(output_dir: Path, lesson_number: int) -> Path | None:
    """Return the lesson deck, copying from _original_cache and enhancing if needed."""
    found = find_lesson_pptx(output_dir, lesson_number)
    if found:
        return found

    cache_dir = output_dir / "_original_cache"
    cache_matches = sorted(cache_dir.glob(f"lesson_{lesson_number}_*.pptx"))
    if not cache_matches:
        return None

    source = cache_matches[0]
    dest = output_dir / source.name
    shutil.copy2(source, dest)
    apply_lesson_slide_enhancements(dest)
    return dest


def count_embedded_media(pptx_path: str | Path) -> int:
    presentation = Presentation(str(pptx_path))
    count = 0
    for slide in presentation.slides:
        for shape in slide.shapes:
            if getattr(shape, "media_type", None) is not None:
                count += 1
    return count


def _lesson_pptx_paths(output_dir: Path, lesson_numbers: list[int]) -> list[Path]:
    paths: list[Path] = []
    seen: set[Path] = set()
    for lesson_number in lesson_numbers:
        path = ensure_lesson_pptx(output_dir, lesson_number)
        if path is None:
            continue
        resolved = path.resolve()
        if resolved not in seen:
            seen.add(resolved)
            paths.append(path)
    return paths


def insert_lesson_audio_batch(
    output_dir: str | Path,
    audio_dir: str | Path,
    lesson_numbers: list[int],
    **kwargs,
) -> list[tuple[Path, int]]:
    output_dir = Path(output_dir)
    results: list[tuple[Path, int]] = []
    for path in _lesson_pptx_paths(output_dir, lesson_numbers):
        results.append(insert_pptx_audio(path, audio_dir, **kwargs))
    return results
