"""Diagnose audio insertion gaps in lesson PPTX files."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pptx import Presentation

from manual_to_slides.generators.pptx_audio_inserter import (
    _iter_text_shapes,
    _sentences_for_shape,
    _slide_has_audio,
    count_embedded_media,
)
from manual_to_slides.generators.pptx_slide_text import _shape_is_marker_only
from manual_to_slides.generators.sentence_audio import (
    build_audio_index,
    expand_marked_sentences,
    find_audio_file,
    lesson_audio_dir,
)


def analyze_lesson(lesson: int, output_dir: Path, audio_root: Path) -> None:
    matches = sorted(output_dir.glob(f"lesson_{lesson}_*.pptx"))
    if not matches:
        matches = sorted(output_dir.glob(f"Lesson {lesson} *.pptx"))
    if not matches:
        print(f"Lesson {lesson}: NO PPTX")
        return

    pptx = matches[0]
    lesson_dir = lesson_audio_dir(audio_root, lesson)
    audio_index = build_audio_index(lesson_dir)
    pres = Presentation(str(pptx))
    last = len(pres.slides) - 1

    inline_with_mp3 = []
    inline_no_mp3 = []
    separate_with_mp3 = []
    separate_no_mp3 = []
    partial_markers = []
    slides_skipped = []

    for idx, slide in enumerate(pres.slides):
        if idx == 0 or idx == last:
            continue
        if _slide_has_audio(slide):
            shapes = list(_iter_text_shapes(slide.shapes))
            inline_on_slide = any(
                expand_marked_sentences(s.text.strip())
                for s in shapes
                if s.text.strip() and not _shape_is_marker_only(s.text.strip())
            )
            if inline_on_slide:
                slides_skipped.append(idx + 1)

        shapes = list(_iter_text_shapes(slide.shapes))
        for shape in shapes:
            text = shape.text.strip()
            if not text or _shape_is_marker_only(text):
                continue

            inline = expand_marked_sentences(text)
            if inline:
                for s in inline:
                    if find_audio_file(s, audio_index):
                        inline_with_mp3.append((idx + 1, s))
                    else:
                        inline_no_mp3.append((idx + 1, s))
            elif "🔊" in text or "🐢" in text:
                partial_markers.append((idx + 1, text[:100]))
            else:
                sents = _sentences_for_shape(shape, shapes)
                for s in sents:
                    if find_audio_file(s, audio_index):
                        separate_with_mp3.append((idx + 1, s))
                    else:
                        separate_no_mp3.append((idx + 1, s))

    media = count_embedded_media(pptx)
    print(f"Lesson {lesson}: {pptx.name}")
    print(f"  MP3 files: {len(set(audio_index.values()))}")
    print(f"  Embedded media: {media}")
    print(
        f"  Inline: {len(inline_with_mp3)} with MP3, {len(inline_no_mp3)} without"
    )
    print(
        f"  Separate-marker: {len(separate_with_mp3)} with MP3, "
        f"{len(separate_no_mp3)} without"
    )
    if slides_skipped:
        print(f"  Slides skipped (has audio): {slides_skipped[:10]}")
    if inline_no_mp3:
        print("  Inline missing MP3:")
        for slide, s in inline_no_mp3[:8]:
            print(f"    slide {slide}: {s!r}")
    if separate_no_mp3:
        print("  Separate missing MP3:")
        for slide, s in separate_no_mp3[:8]:
            print(f"    slide {slide}: {s!r}")
    if partial_markers:
        print("  Partial markers (only one icon?):")
        for slide, t in partial_markers[:5]:
            print(f"    slide {slide}: {t!r}")
    print()


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    output_dir = root / "data" / "output" / "gamma"
    audio_root = root / "data" / "input" / "audio"
    lessons = [int(a) for a in sys.argv[1:]] if len(sys.argv) > 1 else list(range(1, 11))
    for lesson in lessons:
        analyze_lesson(lesson, output_dir, audio_root)


if __name__ == "__main__":
    main()
