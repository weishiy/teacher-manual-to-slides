from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from manual_to_slides.pipeline import LessonPipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Convert a bilingual teacher manual (.docx) into PowerPoint slides."
    )
    parser.add_argument(
        "--input",
        "-i",
        required=True,
        help="Path to the teacher manual .docx file",
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        default="data/output",
        help="Directory for generated decks and images (default: data/output)",
    )
    parser.add_argument(
        "--lesson",
        "-l",
        type=int,
        default=1,
        help="Lesson number to convert (MVP default: 1)",
    )
    parser.add_argument(
        "--skip-images",
        action="store_true",
        help="Skip image download / placeholder generation",
    )
    parser.add_argument(
        "--audio",
        action="store_true",
        help="Generate per-slide audio with edge-tts (off by default; use your own audio)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    args = build_parser().parse_args(argv)

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: input file not found: {input_path}", file=sys.stderr)
        return 1

    try:
        result = LessonPipeline(
            args.output_dir,
            fetch_images=not args.skip_images,
            generate_audio=args.audio,
            pexels_api_key=os.getenv("PEXELS_API_KEY"),
            tts_voice=os.getenv("TTS_VOICE"),
        ).run(input_path, lesson_number=args.lesson)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Lesson {result.lesson.number}: {result.lesson.title}")
    print(f"Slides: {result.slide_count}")
    print(f"PowerPoint: {result.pptx_path}")
    if not args.skip_images:
        print(f"Images: {result.images_dir}")
    if args.audio:
        print(f"Audio: {result.audio_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
