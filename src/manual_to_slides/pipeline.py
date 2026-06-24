from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from manual_to_slides.generators.audio_generator import AudioGenerator
from manual_to_slides.generators.image_fetcher import ImageFetcher
from manual_to_slides.generators.pptx_builder import PptxBuilder
from manual_to_slides.models import Lesson
from manual_to_slides.parser.docx_parser import DocxParser


@dataclass
class PipelineResult:
    lesson: Lesson
    pptx_path: Path
    images_dir: Path
    audio_dir: Path
    slide_count: int


class LessonPipeline:
    """End-to-end conversion for a single lesson."""

    def __init__(
        self,
        output_dir: str | Path,
        *,
        fetch_images: bool = True,
        generate_audio: bool = False,
        pexels_api_key: str | None = None,
        tts_voice: str | None = None,
    ) -> None:
        self.output_dir = Path(output_dir)
        self.fetch_images = fetch_images
        self.generate_audio = generate_audio
        self.pexels_api_key = pexels_api_key
        self.tts_voice = tts_voice

    def run(self, docx_path: str | Path, lesson_number: int = 1) -> PipelineResult:
        docx_path = Path(docx_path)
        lesson_dir = self.output_dir / f"lesson_{lesson_number}"
        images_dir = lesson_dir / "images"
        audio_dir = lesson_dir / "audio"
        pptx_path = lesson_dir / f"lesson_{lesson_number}.pptx"

        lesson_dir.mkdir(parents=True, exist_ok=True)

        parser = DocxParser(docx_path)
        lesson = parser.parse_lesson(lesson_number)
        slides = lesson.slides

        if not slides:
            raise ValueError(f"Lesson {lesson_number} produced no slides.")

        if self.fetch_images:
            ImageFetcher(images_dir, api_key=self.pexels_api_key).attach_images(slides)

        if self.generate_audio:
            AudioGenerator(audio_dir, voice=self.tts_voice).attach_audio(slides)

        PptxBuilder().build(lesson, pptx_path)

        return PipelineResult(
            lesson=lesson,
            pptx_path=pptx_path,
            images_dir=images_dir,
            audio_dir=audio_dir,
            slide_count=len(slides),
        )
