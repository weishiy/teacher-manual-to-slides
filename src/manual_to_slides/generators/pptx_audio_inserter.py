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
    spoken_sentence,
    audio_cache_slug,
    default_tts_voice,
    voice_for_sentence,
    strip_audio_markers_from_text,
)

DEFAULT_POSTER = (
    Path(__file__).resolve().parents[3] / "data" / "assets" / "speaker_icon.png"
)
AUDIO_ICON = Inches(0.34)
ICON_GAP = Inches(0.05)
PAIR_GAP = Inches(0.42)

_MEDIA_SHA1_PATCHED = False


def _patch_media_sha1_lookup() -> None:
    """Skip non-media package parts that break python-pptx dedup lookup."""
    global _MEDIA_SHA1_PATCHED
    if _MEDIA_SHA1_PATCHED:
        return
    from pptx.package import _MediaParts

    def _find_by_sha1(self, sha1):
        for media_part in self:
            if not hasattr(media_part, "sha1"):
                continue
            if media_part.sha1 == sha1:
                return media_part
        return None

    _MediaParts._find_by_sha1 = _find_by_sha1
    _MEDIA_SHA1_PATCHED = True


def _remove_shape(shape) -> None:
    element = shape._element
    element.getparent().remove(element)


_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"


def _resolve_rel_target(rels_path: str, target: str) -> str:
    if target.startswith("/"):
        return target.lstrip("/")
    base_dir = rels_path.rsplit("/", 1)[0]
    if base_dir.endswith("_rels"):
        base_dir = base_dir[: -len("_rels")]
    parts: list[str] = []
    for part in f"{base_dir}/{target}".replace("\\", "/").split("/"):
        if part in {"", "."}:
            continue
        if part == "..":
            if parts:
                parts.pop()
            continue
        parts.append(part)
    return "/".join(parts)


def _purge_orphan_media_rels(path: Path) -> None:
    """Remove relationship entries that point at missing ``ppt/media`` parts."""
    import io
    from xml.etree import ElementTree as ET

    with zipfile.ZipFile(path, "r") as zin:
        names = set(zin.namelist())
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zout:
            for info in zin.infolist():
                data = zin.read(info.filename)
                if info.filename.endswith(".rels") and b"media/" in data:
                    root = ET.fromstring(data)
                    changed = False
                    for rel in list(root.findall(f"{{{_REL_NS}}}Relationship")):
                        target = rel.get("Target", "")
                        if "media/" not in target.replace("\\", "/"):
                            continue
                        resolved = _resolve_rel_target(info.filename, target)
                        if resolved not in names:
                            root.remove(rel)
                            changed = True
                    if changed:
                        data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
                zout.writestr(info, data)
        path.write_bytes(buffer.getvalue())


def _purge_zip_mp3(path: Path) -> None:
    """Drop orphaned MP3 parts left in the package after shape removal."""
    import io

    with zipfile.ZipFile(path, "r") as zin:
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zout:
            for info in zin.infolist():
                if info.filename.startswith("ppt/media/") and info.filename.lower().endswith(
                    ".mp3"
                ):
                    continue
                zout.writestr(info, zin.read(info.filename))
        path.write_bytes(buffer.getvalue())
    _purge_orphan_media_rels(path)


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
    candidates = [cache_dir / f"lesson_{lesson_number}_original.pptx"]
    candidates.extend(
        sorted(
            path
            for path in cache_dir.glob(f"lesson_{lesson_number}_*.pptx")
            if path not in candidates
        )
    )
    for path in candidates:
        if not path.is_file() or _count_zip_mp3(path) > 0:
            continue
        return path
    return None


def _probe_media_insert(path: Path, mp3_path: Path, poster: Path) -> bool:
    """Return True when add_movie fails because the package media index is corrupt."""
    _patch_media_sha1_lookup()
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


def _media_package_looks_corrupt(embedded: int, zip_mp3: int) -> bool:
    if zip_mp3 > embedded:
        return True
    if embedded == zip_mp3 or embedded == zip_mp3 * 2:
        return False
    return True


def _media_insertion_blocked(path: Path, *, mp3_path: Path, poster: Path) -> bool:
    _patch_media_sha1_lookup()
    zip_mp3 = _count_zip_mp3(path)
    if zip_mp3 == 0:
        return False
    embedded = count_embedded_media(path)
    if embedded == 0:
        return True
    if _media_package_looks_corrupt(embedded, zip_mp3):
        return _probe_media_insert(path, mp3_path, poster)
    return False


def strip_embedded_audio(pptx_path: str | Path) -> Path:
    """Remove embedded audio icon shapes and orphaned MP3 package parts."""
    path = Path(pptx_path)
    temp = path.with_suffix(".audio-stripped.pptx")
    presentation = Presentation(str(path))
    for slide in presentation.slides:
        for shape in list(slide.shapes):
            if _is_audio_icon(shape):
                _remove_shape(shape)
    presentation.save(str(temp))
    _purge_zip_mp3(temp)
    shutil.copy2(temp, path)
    temp.unlink(missing_ok=True)
    return path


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


def _is_audio_icon(shape) -> bool:
    return getattr(shape, "media_type", None) is not None or bool(
        shape.name and shape.name.lower().endswith(".mp3")
    )


def _shape_audio_column_left(shape) -> Emu:
    return shape.left + shape.width - (AUDIO_ICON * 2 + ICON_GAP)


def _row_has_audio_pair(
    slide,
    *,
    base_left: Emu,
    row_top: Emu,
    tolerance: Emu,
) -> bool:
    normal_left = base_left
    slow_left = base_left + AUDIO_ICON + ICON_GAP
    has_normal = False
    has_slow = False
    for candidate in slide.shapes:
        if not _is_audio_icon(candidate):
            continue
        if abs(candidate.top - row_top) > tolerance:
            continue
        if abs(candidate.left - normal_left) <= tolerance:
            has_normal = True
        elif abs(candidate.left - slow_left) <= tolerance:
            has_slow = True
    return has_normal and has_slow


def _shape_audio_count(slide, shape, *, max_rows: int = 32) -> int:
    """Count consecutive audio rows aligned with one text shape."""
    base_left = _shape_audio_column_left(shape)
    base_top = shape.top
    tolerance = Inches(0.02)
    rows_found = 0
    for row in range(max_rows):
        row_top = base_top + PAIR_GAP * row
        if _row_has_audio_pair(
            slide,
            base_left=base_left,
            row_top=row_top,
            tolerance=tolerance,
        ):
            rows_found += 1
        else:
            break
    return rows_found * 2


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
            normal, slow = pair
            if slow.resolve() != normal.resolve():
                return normal, slow
            slow = finalize_audio_pair(
                normal,
                key=audio_cache_slug(sentence),
                slow_cache_dir=slow_cache_dir,
                slow_playback_rate=slow_playback_rate,
            )[1]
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
    spoken = spoken_sentence(sentence)
    if not spoken:
        return None
    normal, slow = generate_sentence_pair(
        spoken,
        lesson_dir,
        voice=voice_for_sentence(sentence, default_voice=voice),
        slow_rate=slow_rate,
        slug=audio_cache_slug(sentence),
        slow_cache_dir=slow_cache_dir,
        slow_playback_rate=slow_playback_rate,
    )
    return normal, slow


def _add_audio_icon(slide, mp3_path: Path, *, left: Emu, top: Emu, poster: Path):
    _patch_media_sha1_lookup()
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
    base_left = _shape_audio_column_left(shape)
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
            row += 1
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


def _mp3_matches_sentence(mp3_name: str, sentence: str) -> bool:
    spoken = spoken_sentence(sentence)
    if not spoken:
        return False
    digest = audio_cache_slug(sentence).rsplit("_", 1)[-1]
    return digest in mp3_name.lower()


def _row_audio_shapes(slide, shape, row: int) -> list:
    base_left = _shape_audio_column_left(shape)
    base_top = shape.top + PAIR_GAP * row
    tolerance = Inches(0.02)
    normal_left = base_left
    slow_left = base_left + AUDIO_ICON + ICON_GAP
    matches = []
    for candidate in slide.shapes:
        if not _is_audio_icon(candidate):
            continue
        if abs(candidate.top - base_top) > tolerance:
            continue
        if abs(candidate.left - normal_left) <= tolerance or abs(
            candidate.left - slow_left
        ) <= tolerance:
            matches.append(candidate)
    return matches


def _remove_shape_audio_row(slide, shape, row: int) -> None:
    for icon in _row_audio_shapes(slide, shape, row):
        _remove_shape(icon)


def _repair_mismatched_shape_audio(slide, shape, sentences: list[str]) -> None:
    for row, sentence in enumerate(sentences):
        icons = _row_audio_shapes(slide, shape, row)
        if not icons:
            continue
        if any(_mp3_matches_sentence(icon.name, sentence) for icon in icons):
            continue
        _remove_shape_audio_row(slide, shape, row)


def _practice_sentences_from_shape(shape) -> list[str]:
    """Prefer one sentence per paragraph when a shape uses line breaks."""
    text = shape.text.strip()
    if not text:
        return []

    if hasattr(shape, "text_frame"):
        paragraphs = [paragraph.text.strip() for paragraph in shape.text_frame.paragraphs]
        paragraphs = [paragraph for paragraph in paragraphs if paragraph]
        if len(paragraphs) > 1:
            sentences: list[str] = []
            for paragraph in paragraphs:
                if not _shape_needs_marker_line(paragraph):
                    continue
                parts = split_practice_sentences(paragraph)
                sentences.extend(parts if parts else [paragraph])
            if sentences:
                return sentences

    return split_practice_sentences(text)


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

    return _practice_sentences_from_shape(shape)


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
    _patch_media_sha1_lookup()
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
    voice = voice or default_tts_voice()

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
        if cache and not _media_insertion_blocked(
            cache, mp3_path=sample_mp3, poster=normal_poster
        ):
            print(
                f"  Resetting corrupt media package from cache: {source.name}",
                file=__import__("sys").stderr,
            )
            _reset_pptx_from_cache(source, cache)
        else:
            print(
                f"  Stripping corrupt embedded audio before re-insert: {source.name}",
                file=__import__("sys").stderr,
            )
            strip_embedded_audio(source)
            apply_lesson_slide_enhancements(source)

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
            _repair_mismatched_shape_audio(slide, shape, sentences)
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


def snapshot_lesson_cache(pptx_path: str | Path, output_dir: str | Path) -> Path:
    """Keep a clean pre-audio copy for corrupt-package recovery."""
    source = Path(pptx_path)
    cache_dir = Path(output_dir) / "_original_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    target = cache_dir / source.name
    shutil.copy2(source, target)
    return target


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
            if _is_audio_icon(shape):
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
