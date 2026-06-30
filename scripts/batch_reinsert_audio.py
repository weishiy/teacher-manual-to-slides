"""Reset lesson decks from cache, re-insert audio at 0.75× slow, restore cover/end."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from manual_to_slides.generators.pptx_audio_inserter import (
    count_embedded_media,
    insert_pptx_audio,
)
from manual_to_slides.generators.pptx_slide_restore import (
    find_lesson_pptx,
    restore_cover_end_from_cache,
)
from manual_to_slides.generators.pptx_slide_text import apply_lesson_slide_enhancements


def main() -> int:
    output_dir = ROOT / "data" / "output" / "gamma"
    cache_dir = output_dir / "_original_cache"
    audio_dir = output_dir / "audio"

    for lesson in range(1, 11):
        target = find_lesson_pptx(output_dir, lesson)
        cache_matches = sorted(cache_dir.glob(f"lesson_{lesson}_*.pptx"))
        if target is None:
            print(f"Lesson {lesson}: no target PPTX, skip")
            continue
        if not cache_matches:
            print(f"Lesson {lesson}: no cache, skip")
            continue

        print(f"Lesson {lesson}: reset from {cache_matches[0].name}")
        shutil.copy2(cache_matches[0], target)
        apply_lesson_slide_enhancements(target)

        print(f"Lesson {lesson}: inserting audio...")
        _, added = insert_pptx_audio(
            target,
            audio_dir,
            use_tts=True,
            skip_existing=False,
            slow_playback_rate=0.75,
        )

        restore_cover_end_from_cache(target, cache_dir, lesson)
        media = count_embedded_media(target)
        print(f"Lesson {lesson}: done (+{added} icons, {media} total) -> {target.name}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
