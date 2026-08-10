"""Trace sentence detection on a slide."""
from __future__ import annotations

import sys
from pathlib import Path

from pptx import Presentation

from manual_to_slides.generators.pptx_audio_inserter import (
    _iter_text_shapes,
    _sentences_for_shape,
    _shape_audio_count,
)
from manual_to_slides.generators.pptx_slide_text import _shape_needs_marker_line


def main() -> None:
    path = Path(sys.argv[1])
    slide_index = int(sys.argv[2]) - 1
    prs = Presentation(str(path))
    slide = prs.slides[slide_index]
    shapes = list(_iter_text_shapes(slide.shapes))
    for index, shape in enumerate(shapes):
        text = shape.text.strip()
        if not text:
            continue
        sentences = _sentences_for_shape(shape, shapes)
        safe = text[:60].encode("ascii", "backslashreplace").decode()
        print(
            f"shape={index} needs={_shape_needs_marker_line(text)} "
            f"audio={_shape_audio_count(slide, shape)} sents={len(sentences)}"
        )
        print(f"  text: {safe}")
        for sentence in sentences:
            print(f"    - {sentence.encode('ascii', 'backslashreplace').decode()}")


if __name__ == "__main__":
    main()
