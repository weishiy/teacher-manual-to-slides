"""Audit which MP3 files are embedded in a lesson PPTX."""
from __future__ import annotations

import hashlib
import re
import sys
import zipfile
from pathlib import Path


def md5(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def index_all_audio(*roots: Path) -> dict[str, Path]:
    out: dict[str, Path] = {}
    for root in roots:
        if not root.exists():
            continue
        for path in root.rglob("*.mp3"):
            out[md5(path.read_bytes())] = path
    return out


def audit(pptx_path: Path, audio_root: Path) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    lookup = index_all_audio(
        audio_root,
        Path("data/output/gamma/audio"),
    )

    with zipfile.ZipFile(pptx_path) as z:
        embedded = {
            name: z.read(name)
            for name in z.namelist()
            if name.endswith(".mp3")
        }

    print(f"PPTX: {pptx_path.name}")
    print(f"Embedded unique MP3: {len(embedded)}")
    user = tts = other = 0
    for name, data in sorted(embedded.items()):
        h = md5(data)
        src = lookup.get(h)
        if src is None:
            other += 1
            print(f"  ? {name} ({len(data)} bytes)")
        elif "input" in str(src).lower():
            user += 1
            print(f"  OK {name} <- {src.relative_to(audio_root.parent.parent)}")
        elif "gamma/audio" in str(src).replace("\\", "/"):
            tts += 1
            print(f"  TTS {name} <- {src}")
        else:
            other += 1
            print(f"  ?? {name} <- {src}")

    print(f"Summary: user={user} tts={tts} unknown={other}")

    # slide 3 detail
    with zipfile.ZipFile(pptx_path) as z:
        rels = dict(
            re.findall(
                r'Id="(rId\d+)".*Target="\.\./media/(media\d+\.mp3)"',
                z.read("ppt/slides/_rels/slide3.xml.rels").decode("utf-8"),
            )
        )
        xml = z.read("ppt/slides/slide3.xml").decode("utf-8")
        ids = re.findall(r'r:embed="(rId\d+)"', xml)
    print("\nSlide 3 audio refs:")
    for rid in ids:
        media = rels.get(rid, "?")
        data = embedded.get(f"ppt/media/{media}")
        if data:
            src = lookup.get(md5(data), Path("UNKNOWN"))
            print(f"  {rid} -> {media} -> {src}")


if __name__ == "__main__":
    root = Path("data/input/audio")
    audit(Path(sys.argv[1]), root)
