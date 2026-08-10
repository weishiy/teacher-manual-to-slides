from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from manual_to_slides.generators.pptx_notes_processor import process_pptx
from manual_to_slides.generators.pptx_audio_inserter import (
    count_embedded_media,
    insert_lesson_audio_batch,
)
from manual_to_slides.generators.speaker_notes_inserter import insert_speaker_notes_batch
from manual_to_slides.generators.warmup_notes_inserter import insert_warmup_notes_batch
from manual_to_slides.integrations.gamma_client import GammaAPIError, GammaClient
from manual_to_slides.integrations.gamma_urls import parse_gamma_doc_url, resolve_template_id
from manual_to_slides.integrations.gamma_pipeline import GammaBatchPipeline, discover_lessons


def _parse_lessons(value: str, docx_path: Path) -> list[int]:
    if value.lower() == "all":
        lessons = discover_lessons(docx_path)
        if not lessons:
            raise ValueError("No lessons found in the manual.")
        return lessons
    return [int(part.strip()) for part in value.split(",") if part.strip()]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Batch-generate lesson decks with the Gamma API."
    )
    parser.add_argument(
        "--reference-pptx",
        default="data/input/Lesson 1.pptx",
        help="Local PPTX used as the visual/style reference for Gamma template mode",
    )
    parser.add_argument(
        "--input", "-i", help="Course content source (.txt, .docx)"
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        default="data/output/gamma",
        help="Folder for exported PPTX files",
    )
    parser.add_argument(
        "--lessons",
        "-l",
        default="1",
        help='Lesson numbers to generate, e.g. "1" or "1,2,3" or "all"',
    )
    parser.add_argument(
        "--mode",
        choices=["template", "generate"],
        default="template",
        help="template = remix your Gamma design (recommended); generate = exact manual content",
    )
    parser.add_argument(
        "--template-id",
        help="Gamma template gammaId starting with g_ (or set GAMMA_TEMPLATE_ID)",
    )
    parser.add_argument(
        "--template-url",
        help="Gamma docs URL; used to show setup help if template ID is missing",
    )
    parser.add_argument(
        "--theme-id",
        help="Gamma themeId (or set GAMMA_THEME_ID in .env)",
    )
    parser.add_argument(
        "--list-themes",
        action="store_true",
        help="List available Gamma themes and exit",
    )
    parser.add_argument(
        "--insert-speaker-notes",
        action="store_true",
        help="Insert per-slide NOTES from Course1-10.txt into speaker notes",
    )
    parser.add_argument(
        "--insert-warmup-notes",
        action="store_true",
        help="Insert each lesson's manual opening block (0–5 min) into slide 3 speaker notes",
    )
    parser.add_argument(
        "--insert-audio",
        action="store_true",
        help="Embed normal/slow MP3 audio icons for sentences marked with 🔊 🐢",
    )
    parser.add_argument(
        "--audio-dir",
        default="data/input/audio",
        help="Root folder for pre-recorded MP3 files (Lesson N/*.mp3) with --insert-audio",
    )
    parser.add_argument(
        "--audio-poster",
        help="PNG poster frame for audio icons (default: data/assets/speaker_icon.png)",
    )
    parser.add_argument(
        "--no-tts",
        action="store_true",
        help="With --insert-audio, only use existing MP3 files; do not generate speech",
    )
    parser.add_argument(
        "--normalize-notes-on-export",
        action="store_true",
        help="After Gamma export, move Chinese/helper text into speaker notes (offline edit)",
    )
    parser.add_argument(
        "--normalize-notes",
        help="Move Chinese/helper text into speaker notes for an existing PPTX (no API call)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the Gamma prompt/text without calling the API",
    )
    parser.add_argument(
        "--preview-lesson",
        type=int,
        default=1,
        help="Lesson number used with --dry-run",
    )
    return parser


def _template_id_from_args(args) -> str | None:
    env_id = os.getenv("GAMMA_TEMPLATE_ID")
    env_url = os.getenv("GAMMA_TEMPLATE_URL")
    return args.template_id or env_id or None


def _show_template_setup(url: str) -> None:
    parsed = parse_gamma_doc_url(url)
    print("Gamma design URL recognized:")
    print(f"  title: {parsed.title_part}")
    print(f"  slug:  {parsed.slug}")
    print()
    try:
        resolve_template_id(template_url=url)
    except ValueError as exc:
        print(exc)


def resolve_input_docx(path: str | None) -> Path:
    if path:
        candidate = Path(path)
        if candidate.exists():
            return candidate
        raise FileNotFoundError(f"Input file not found: {candidate}")

    input_dir = Path("data/input")
    txt_files = sorted(
        list(input_dir.glob("Course*.txt")) + list(input_dir.glob("course*.txt")),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if txt_files:
        return txt_files[0]

    course_files = sorted(
        list(input_dir.glob("Course*.docx")) + list(input_dir.glob("course*.docx")),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if course_files:
        return course_files[0]

    docx_files = sorted(input_dir.glob("*.docx"), key=lambda p: p.stat().st_size, reverse=True)
    if not docx_files:
        raise FileNotFoundError("No .docx file found in data/input/")
    return docx_files[0]


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    api_key = os.getenv("GAMMA_API_KEY", "")

    if args.insert_speaker_notes:
        try:
            input_path = resolve_input_docx(args.input)
            lessons = _parse_lessons(args.lessons, input_path)
        except (FileNotFoundError, ValueError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        reports = insert_speaker_notes_batch(input_path, args.output_dir, lessons)
        if not reports:
            print("Error: no matching PPTX files found.", file=sys.stderr)
            return 1
        for report in reports:
            print(f"Lesson {report.lesson_number}: {report.slides_updated} slides updated -> {report.pptx_path}")
            if report.count_mismatch:
                print(f"  Warning: parsed slide count differs from PPTX slide count.")
            if report.slides_without_notes:
                print(f"  Slides without NOTES in source (left unchanged): {report.slides_without_notes}")
        return 0

    if args.insert_warmup_notes:
        try:
            input_path = resolve_input_docx(args.input)
            lessons = _parse_lessons(args.lessons, input_path)
        except (FileNotFoundError, ValueError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        updated = insert_warmup_notes_batch(input_path, args.output_dir, lessons)
        if not updated:
            print("Error: no matching PPTX files found.", file=sys.stderr)
            return 1
        for path in updated:
            print(f"Warm-up notes inserted: {path}")
        return 0

    if args.insert_audio:
        try:
            if args.lessons.lower() == "all":
                input_path = resolve_input_docx(args.input)
                lessons = _parse_lessons(args.lessons, input_path)
            else:
                lessons = [
                    int(part.strip())
                    for part in args.lessons.split(",")
                    if part.strip()
                ]
        except (FileNotFoundError, ValueError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        try:
            results = insert_lesson_audio_batch(
                args.output_dir,
                args.audio_dir,
                lessons,
                poster_path=args.audio_poster,
                use_tts=not args.no_tts,
            )
        except FileNotFoundError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        if not results:
            print("Error: no matching PPTX files found.", file=sys.stderr)
            return 1
        for path, count in results:
            media = count_embedded_media(path)
            print(f"Audio inserted ({count} new clips, {media} total icons): {path}")
        return 0

    if args.normalize_notes:
        target = process_pptx(args.normalize_notes)
        print(f"Normalized speaker notes: {target}")
        return 0

    if args.list_themes:
        if not api_key:
            print("Error: set GAMMA_API_KEY in .env first.", file=sys.stderr)
            return 1
        try:
            themes = GammaClient(api_key).list_themes()
        except GammaAPIError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        for theme in themes:
            theme_id = theme.get("id") or theme.get("themeId")
            name = theme.get("name") or theme.get("title") or "Unnamed theme"
            print(f"{theme_id}\t{name}")
        return 0

    try:
        input_path = resolve_input_docx(args.input)
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.dry_run:
        pipeline = GammaBatchPipeline(
            api_key or "dry-run",
            args.output_dir,
            mode=args.mode,
            template_gamma_id=_template_id_from_args(args),
            theme_id=args.theme_id or os.getenv("GAMMA_THEME_ID"),
            post_process_notes=args.normalize_notes_on_export,
        )
        print(pipeline.preview(input_path, args.preview_lesson))
        return 0

    template_id = _template_id_from_args(args)
    template_url = args.template_url or os.getenv("GAMMA_TEMPLATE_URL")
    if args.mode == "template" and not template_id:
        if template_url:
            try:
                _show_template_setup(template_url)
            except ValueError as exc:
                print(f"Error: {exc}", file=sys.stderr)
            return 1
        print(
            "Error: set GAMMA_TEMPLATE_ID=g_... or pass --template-url with your Gamma link.",
            file=sys.stderr,
        )
        return 1

    if not api_key:
        print("Error: set GAMMA_API_KEY in .env first.", file=sys.stderr)
        return 1

    try:
        lessons = _parse_lessons(args.lessons, input_path)
        result = GammaBatchPipeline(
            api_key,
            args.output_dir,
            mode=args.mode,
            template_gamma_id=template_id,
            theme_id=args.theme_id or os.getenv("GAMMA_THEME_ID"),
            post_process_notes=args.normalize_notes_on_export,
            reference_pptx=args.reference_pptx,
        ).run(input_path, lessons)
    except (ValueError, GammaAPIError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    for item in result.items:
        print(f"Lesson {item.lesson_number}: {item.lesson_title}")
        print(f"  generationId: {item.generation_id}")
        if item.gamma_url:
            print(f"  gammaUrl: {item.gamma_url}")
        if item.export_path:
            print(f"  export: {item.export_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
