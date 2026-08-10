"""Debug audio placement on a lesson slide."""
from __future__ import annotations

import sys
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches

from manual_to_slides.generators.pptx_audio_inserter import (
    PAIR_GAP,
    _iter_text_shapes,
    _shape_audio_column_left,
    _shape_audio_count,
    _sentences_for_shape,
)

path = Path(sys.argv[1])
slide_index = int(sys.argv[2]) - 1
prs = Presentation(str(path))
slide = prs.slides[slide_index]
shapes = list(_iter_text_shapes(slide.shapes))
print(f"PAIR_GAP={PAIR_GAP} tolerance={Inches(0.08)}")
for i, shape in enumerate(shapes):
    if not shape.text.strip():
        continue
    col = _shape_audio_column_left(shape)
    print(
        f"Shape {i}: top={shape.top} left={shape.left} width={shape.width} "
        f"col_left={col} audio_count={_shape_audio_count(slide, shape)} "
        f"sents={len(_sentences_for_shape(shape, shapes))}"
    )
    print(f"  text: {shape.text[:80]!r}")
