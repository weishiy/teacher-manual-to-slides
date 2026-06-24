"""Deep-inspect reference PPTX layout for replication."""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE


def emu_to_pt(emu) -> str:
    if emu is None:
        return "None"
    return f"{emu / 12700:.1f}pt"


def inspect(path: Path) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    prs = Presentation(str(path))

    with zipfile.ZipFile(path) as z:
        if "ppt/theme/theme1.xml" in z.namelist():
            theme = z.read("ppt/theme/theme1.xml").decode("utf-8")
            for tag in ("accent1", "accent2", "dk1", "lt1", "majorFont", "minorFont"):
                if tag in theme:
                    idx = theme.index(tag)
                    print("theme snippet:", theme[idx : idx + 120].replace("\n", " "))

    print(f"slides={len(prs.slides)} size={prs.slide_width.inches:.2f}x{prs.slide_height.inches:.2f}")

    for i, slide in enumerate(prs.slides, 1):
        print(f"\n=== Slide {i} ===")
        for shape in slide.shapes:
            name = getattr(shape, "name", "?")
            if shape.has_text_frame:
                tf = shape.text_frame
                print(
                    f"TEXT [{name}] pos=({shape.left.inches:.2f},{shape.top.inches:.2f}) "
                    f"size=({shape.width.inches:.2f}x{shape.height.inches:.2f})"
                )
                for pi, p in enumerate(tf.paragraphs):
                    if not p.text.strip() and pi > 6:
                        break
                    txt = p.text.replace("\n", "\\n")[:90]
                    run_info = ""
                    if p.runs:
                        r = p.runs[0]
                        run_info = (
                            f" font={r.font.name} size={emu_to_pt(r.font.size)} "
                            f"bold={r.font.bold} color={getattr(r.font.color.rgb, '__str__', lambda: None)()}"
                        )
                    print(f"  p{pi}: {txt!r} align={p.alignment}{run_info}")
            elif shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                print(
                    f"PIC [{name}] pos=({shape.left.inches:.2f},{shape.top.inches:.2f}) "
                    f"size=({shape.width.inches:.2f}x{shape.height.inches:.2f})"
                )
            elif shape.shape_type == MSO_SHAPE_TYPE.TABLE:
                print(f"TABLE [{name}]")
            else:
                print(f"SHAPE type={shape.shape_type} [{name}]")


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        r"C:\Users\shiya\Downloads\Foundation vocabulary class slides 1.pptx"
    )
    inspect(target)
