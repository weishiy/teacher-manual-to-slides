"""Verify audio insertion coverage against available MP3 files."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from manual_to_slides.generators.pptx_audio_inserter import (
    _iter_text_shapes,
    _sentences_for_shape,
    count_embedded_media,
)
from manual_to_slides.generators.pptx_slide_text import _shape_is_marker_only
from manual_to_slides.generators.sentence_audio import (
    build_audio_index,
    find_audio_file,
    lesson_audio_dir,
)
from pptx import Presentation


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    output_dir = root / "data" / "output" / "gamma"
    audio_root = root / "data" / "input" / "audio"

    for lesson in range(1, 11):
        matches = sorted(output_dir.glob(f"lesson_{lesson}_*.pptx"))
        if not matches:
            matches = sorted(output_dir.glob(f"Lesson {lesson} *.pptx"))
        if not matches:
            continue

        pptx = matches[0]
        lesson_dir = lesson_audio_dir(audio_root, lesson)
        audio_index = build_audio_index(lesson_dir)
        pres = Presentation(str(pptx))
        last = len(pres.slides) - 1

        eligible = []
        with_mp3 = []
        without_mp3 = []

        for idx, slide in enumerate(pres.slides):
            if idx == 0 or idx == last:
                continue
            shapes = list(_iter_text_shapes(slide.shapes))
            for shape in shapes:
                text = shape.text.strip()
                if not text or _shape_is_marker_only(text):
                    continue
                for sentence in _sentences_for_shape(shape, shapes):
                    eligible.append(sentence)
                    if find_audio_file(sentence, audio_index):
                        with_mp3.append(sentence)
                    else:
                        without_mp3.append(sentence)

        media = count_embedded_media(pptx)
        expected_icons = len(with_mp3) * 2
        print(f"Lesson {lesson}: {pptx.name}")
        print(
            f"  eligible={len(eligible)} with_mp3={len(with_mp3)} "
            f"no_mp3={len(without_mp3)} media={media} expected_icons={expected_icons}"
        )
        if media != expected_icons:
            print(f"  GAP: media icons differ from expected by {media - expected_icons}")
        if without_mp3:
            unique = sorted(set(without_mp3))
            print(f"  missing MP3 ({len(unique)}):")
            for s in unique[:6]:
                print(f"    - {s}")
            if len(unique) > 6:
                print(f"    ... and {len(unique) - 6} more")
        print()


if __name__ == "__main__":
    main()
