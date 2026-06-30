from __future__ import annotations

import re
import zipfile
from pathlib import Path

from dotenv import load_dotenv

from manual_to_slides.integrations.gamma_client import GammaClient


def _slide_zip_paths(slide_number: int) -> tuple[str, str, str, str]:
    """Return slide and notesSlide xml + rels paths (1-based slide number)."""
    return (
        f"ppt/slides/slide{slide_number}.xml",
        f"ppt/slides/_rels/slide{slide_number}.xml.rels",
        f"ppt/notesSlides/notesSlide{slide_number}.xml",
        f"ppt/notesSlides/_rels/notesSlide{slide_number}.xml.rels",
    )


def _package_path_from_rel_target(target: str) -> str | None:
    target = target.strip()
    if target.startswith("../"):
        return "ppt/" + target.removeprefix("../")
    if target.startswith("/"):
        return target.lstrip("/")
    return None


def _media_paths_from_rels(rels_xml: bytes) -> list[str]:
    text = rels_xml.decode("utf-8")
    paths: list[str] = []
    for target in re.findall(r'Target="([^"]+)"', text):
        if "media/" not in target and "image" not in target.lower():
            continue
        package_path = _package_path_from_rel_target(target)
        if package_path and package_path not in paths:
            paths.append(package_path)
    return paths


def restore_slides_from_original(
    current_path: str | Path,
    original_path: str | Path,
    *,
    slide_numbers: tuple[int, ...] = (1, 14),
) -> Path:
    """Replace selected slides (and their notes) in current PPTX from an original export."""
    current_path = Path(current_path)
    original_path = Path(original_path)

    with zipfile.ZipFile(original_path, "r") as z_orig:
        with zipfile.ZipFile(current_path, "r") as z_cur:
            items = list(z_cur.infolist())
            data = {info.filename: z_cur.read(info.filename) for info in items}

        media_paths: set[str] = set()
        for slide_number in slide_numbers:
            for name in _slide_zip_paths(slide_number):
                if name in z_orig.namelist():
                    data[name] = z_orig.read(name)
                if name.endswith(".xml.rels") and name in z_orig.namelist():
                    media_paths.update(_media_paths_from_rels(z_orig.read(name)))

        existing = {info.filename for info in items}
        for media_path in media_paths:
            if media_path not in z_orig.namelist():
                continue
            data[media_path] = z_orig.read(media_path)
            if media_path not in existing:
                items.append(zipfile.ZipInfo(filename=media_path))
                existing.add(media_path)

        content_types = "[Content_Types].xml"
        if content_types in z_orig.namelist() and content_types in data:
            data[content_types] = _merge_content_types(
                data[content_types],
                z_orig.read(content_types),
                media_paths,
            )

        with zipfile.ZipFile(current_path, "w") as z_out:
            for info in items:
                z_out.writestr(info, data[info.filename])

    return current_path


def _merge_content_types(
    current_xml: bytes,
    original_xml: bytes,
    media_paths: set[str],
) -> bytes:
    """Add content-type overrides from the original for restored media files."""
    text = current_xml.decode("utf-8")
    orig_text = original_xml.decode("utf-8")
    for media_path in media_paths:
        part_name = "/" + media_path
        if part_name in text:
            continue
        pattern = rf'<Override[^>]+PartName="{re.escape(part_name)}"[^>]*/>'
        match = re.search(pattern, orig_text)
        if match:
            insert_at = text.rfind("</Types>")
            if insert_at != -1:
                text = text[:insert_at] + match.group(0) + text[insert_at:]
    return text.encode("utf-8")


def restore_cover_end_from_cache(
    current_path: str | Path,
    cache_dir: str | Path,
    lesson_number: int,
) -> Path:
    """Restore cover and end slides from the Gamma original export in cache."""
    cache_dir = Path(cache_dir)
    matches = sorted(cache_dir.glob(f"lesson_{lesson_number}_*.pptx"))
    if not matches:
        raise FileNotFoundError(f"No cache PPTX for lesson {lesson_number} in {cache_dir}")
    return restore_slides_from_original(current_path, matches[0], slide_numbers=(1, 14))


def restore_cover_end_batch(
    output_dir: str | Path,
    lesson_numbers: range | list[int],
    *,
    cache_dir: str | Path | None = None,
) -> list[Path]:
    output_dir = Path(output_dir)
    cache_dir = Path(cache_dir) if cache_dir else output_dir / "_original_cache"
    updated: list[Path] = []
    for lesson_number in lesson_numbers:
        current = find_lesson_pptx(output_dir, lesson_number)
        if current is None:
            continue
        restore_cover_end_from_cache(current, cache_dir, lesson_number)
        updated.append(current)
    return updated


def _read_batch_log(log_path: Path) -> str:
    raw = log_path.read_bytes()
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16")
    if b"\x00" in raw[:80]:
        return raw.decode("utf-16-le")
    return raw.decode("utf-8", errors="replace")


def _parse_batch_generations(log_path: Path) -> dict[int, str]:
    text = _read_batch_log(log_path)
    generations: dict[int, str] = {}
    current_lesson: int | None = None
    for line in text.splitlines():
        lesson_match = re.match(r"Lesson\s+(\d+):", line)
        if lesson_match:
            current_lesson = int(lesson_match.group(1))
            continue
        gen_match = re.match(r"\s+generationId:\s+(\S+)", line)
        if gen_match and current_lesson is not None:
            generations[current_lesson] = gen_match.group(1)
            current_lesson = None
    return generations


def find_lesson_pptx(output_dir: Path, lesson_number: int) -> Path | None:
    matches = [
        path
        for path in sorted(output_dir.glob("lesson_*_*.pptx"))
        if re.match(rf"lesson_{lesson_number}_", path.name, re.IGNORECASE)
    ]
    if matches:
        return matches[0]
    alt = sorted(output_dir.glob(f"Lesson {lesson_number} *.pptx"))
    return alt[0] if alt else None


def restore_lesson_opening_closing_slides(
    output_dir: str | Path,
    lesson_number: int,
    generation_id: str,
    *,
    api_key: str | None = None,
    cache_dir: str | Path | None = None,
) -> Path | None:
    output_dir = Path(output_dir)
    target = find_lesson_pptx(output_dir, lesson_number)
    if target is None:
        return None

    cache_dir = Path(cache_dir) if cache_dir else output_dir / "_original_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    original_path = cache_dir / f"lesson_{lesson_number}_original.pptx"

    if not original_path.exists():
        load_dotenv()
        key = api_key or __import__("os").getenv("GAMMA_API_KEY")
        if not key:
            raise ValueError("GAMMA_API_KEY is required to download the original export.")
        client = GammaClient(key)
        result = client.get_generation(generation_id)
        if not result.export_url:
            raise ValueError(f"No export URL for generation {generation_id}")
        client.download_export(result.export_url, str(original_path))

    restore_slides_from_original(target, original_path)
    return target


def restore_lessons_from_batch_log(
    output_dir: str | Path,
    log_path: str | Path,
    lesson_numbers: list[int] | None = None,
    *,
    api_key: str | None = None,
) -> list[Path]:
    output_dir = Path(output_dir)
    log_path = Path(log_path)
    generations = _parse_batch_generations(log_path)
    numbers = lesson_numbers or sorted(generations.keys())
    restored: list[Path] = []

    for lesson_number in numbers:
        generation_id = generations.get(lesson_number)
        if not generation_id:
            continue
        path = restore_lesson_opening_closing_slides(
            output_dir,
            lesson_number,
            generation_id,
            api_key=api_key,
        )
        if path is not None:
            restored.append(path)

    return restored
