from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

from manual_to_slides.generators.pptx_audio_inserter import _count_zip_mp3, strip_embedded_audio

OUTPUT = Path("data/output/gamma")
CACHE = OUTPUT / "_original_cache"
LESSONS = [2, 3, 4, 6, 7, 8, 9]


def cache_for_lesson(lesson: int) -> Path | None:
    matches = sorted(CACHE.glob(f"lesson_{lesson}_*.pptx"))
    if not matches:
        return None
    clean = [p for p in matches if _count_zip_mp3(p) == 0]
    return clean[-1] if clean else matches[-1]


def output_for_lesson(lesson: int) -> Path | None:
    matches = sorted(OUTPUT.glob(f"lesson_{lesson}_*.pptx"))
    matches = [p for p in matches if "_original" not in p.name and "regen" not in p.name]
    return matches[0] if matches else None


def prepare_clean_source(cache: Path) -> Path:
    if _count_zip_mp3(cache) == 0:
        return cache
    temp = CACHE / f"lesson_{cache.stem.split('_')[1]}_clean.pptx"
    shutil.copy2(cache, temp)
    strip_embedded_audio(temp)
    return temp


for lesson in LESSONS:
    cache = cache_for_lesson(lesson)
    dest = output_for_lesson(lesson)
    if cache is None or dest is None:
        print(f"L{lesson}: SKIP")
        continue
    source = prepare_clean_source(cache)
    shutil.copy2(source, dest)
    print(f"L{lesson}: restored from {source.name}")
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "manual_to_slides.gamma_cli",
            "--insert-audio",
            "--lessons",
            str(lesson),
            "--audio-dir",
            "data/output/gamma/audio",
            "-o",
            "data/output/gamma",
        ],
        cwd=Path(__file__).resolve().parents[1],
    )
    if result.returncode != 0:
        print(f"L{lesson}: audio insert FAILED (exit {result.returncode})")
        continue
    subprocess.run(
        [
            sys.executable,
            "-m",
            "manual_to_slides.gamma_cli",
            "--insert-speaker-notes",
            "-i",
            "data/input/Course1-10.txt",
            "-o",
            "data/output/gamma",
            "-l",
            str(lesson),
        ],
        cwd=Path(__file__).resolve().parents[1],
        check=False,
    )
    subprocess.run(
        [
            sys.executable,
            "-c",
            f"from manual_to_slides.generators.pptx_slide_text import fit_lesson_slide_text_batch; fit_lesson_slide_text_batch('data/output/gamma', [{lesson}])",
        ],
        cwd=Path(__file__).resolve().parents[1],
        check=False,
    )
    print(f"L{lesson}: done")

subprocess.run([sys.executable, "scripts/scan_legacy_audio.py"], cwd=Path(__file__).resolve().parents[1])
