from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from docx import Document

from manual_to_slides.integrations.gamma_client import GammaClient, GammaGenerationResult
from manual_to_slides.parser import get_docx_parser
from manual_to_slides.integrations.gamma_content import (
    discover_lesson_numbers,
    estimate_num_cards,
    lesson_to_gamma_text,
    lesson_to_template_prompt,
    sanitize_filename,
)
from manual_to_slides.integrations.gamma_urls import is_api_gamma_id, resolve_template_id
from manual_to_slides.generators.pptx_notes_processor import process_pptx
from manual_to_slides.utils.text import normalize_whitespace


@dataclass
class GammaBatchItemResult:
    lesson_number: int
    lesson_title: str
    generation_id: str
    gamma_url: str | None
    export_path: Path | None
    mode: str


@dataclass
class GammaBatchResult:
    items: list[GammaBatchItemResult]


class GammaBatchPipeline:
    """Batch-generate lesson decks through the Gamma API."""

    def __init__(
        self,
        api_key: str,
        output_dir: str | Path,
        *,
        mode: str = "template",
        template_gamma_id: str | None = None,
        theme_id: str | None = None,
        export_as: str = "pptx",
        poll_interval: float = 5.0,
        poll_timeout: float = 600.0,
        post_process_notes: bool = False,
        reference_pptx: str | Path | None = None,
    ) -> None:
        self.client = GammaClient(api_key)
        self.output_dir = Path(output_dir)
        self.mode = mode
        self.template_gamma_id = template_gamma_id
        self.theme_id = theme_id
        self.export_as = export_as
        self.poll_interval = poll_interval
        self.poll_timeout = poll_timeout
        self.post_process_notes = post_process_notes
        self.reference_pptx = Path(reference_pptx) if reference_pptx else Path("data/input/Lesson 1.pptx")

    def run(self, docx_path: str | Path, lesson_numbers: list[int]) -> GammaBatchResult:
        docx_path = Path(docx_path)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        parser = get_docx_parser(docx_path)

        items: list[GammaBatchItemResult] = []
        for lesson_number in lesson_numbers:
            lesson = parser.parse_lesson(lesson_number)
            title = f"Lesson {lesson.number} – {lesson.title}"
            generation_id = self._start_generation(lesson_number, lesson, title)
            result = self.client.wait_for_completion(
                generation_id,
                poll_interval=self.poll_interval,
                timeout=self.poll_timeout,
            )
            export_path = self._save_export(result, lesson_number, lesson.title)
            items.append(
                GammaBatchItemResult(
                    lesson_number=lesson_number,
                    lesson_title=lesson.title,
                    generation_id=generation_id,
                    gamma_url=result.gamma_url,
                    export_path=export_path,
                    mode=self.mode,
                )
            )
        return GammaBatchResult(items=items)

    def preview(self, docx_path: str | Path, lesson_number: int) -> str:
        lesson = get_docx_parser(docx_path).parse_lesson(lesson_number)
        if self.mode == "template":
            return lesson_to_template_prompt(lesson)
        return lesson_to_gamma_text(lesson)

    def _start_generation(self, lesson_number: int, lesson, title: str) -> str:
        if self.mode == "template":
            if not self.template_gamma_id:
                raise ValueError(
                    "Template mode requires GAMMA_TEMPLATE_ID (must start with g_)."
                )
            if not is_api_gamma_id(self.template_gamma_id):
                resolve_template_id(template_id=self.template_gamma_id)
            prompt = lesson_to_template_prompt(
                lesson,
                reference_pptx=str(self.reference_pptx),
            )
            return self.client.create_from_template(
                prompt,
                self.template_gamma_id,
                title=title,
                theme_id=self.theme_id,
                export_as=self.export_as,
            )

        input_text = lesson_to_gamma_text(lesson)
        instructions = (
            "Create a bilingual ESL foundation lesson deck. Use the exact text provided. "
            "Do not invent new lesson content. Each CARD section becomes one slide. "
            "Keep ⏰ time-block headers, bilingual labels, icons, generous whitespace, "
            "and audio markers [ 🔊 normal ] [ 🐢 slower ] beside English lines."
        )
        return self.client.create_generation(
            input_text,
            title=title,
            theme_id=self.theme_id,
            num_cards=estimate_num_cards(lesson),
            export_as=self.export_as,
            text_mode="preserve",
            card_split="inputTextBreaks",
            additional_instructions=instructions,
        )

    def _save_export(
        self, result: GammaGenerationResult, lesson_number: int, lesson_title: str
    ) -> Path | None:
        if not result.export_url:
            return None

        suffix = ".pptx" if self.export_as == "pptx" else f".{self.export_as}"
        filename = f"lesson_{lesson_number}_{sanitize_filename(lesson_title)}{suffix}"
        target = self.output_dir / filename
        self.client.download_export(result.export_url, str(target))
        if self.export_as == "pptx" and self.post_process_notes:
            process_pptx(target)
        return target


def discover_lessons(docx_path: str | Path) -> list[int]:
    parser = get_docx_parser(docx_path)
    if hasattr(parser, "lesson_numbers"):
        return parser.lesson_numbers()
    paragraphs = [
        normalize_whitespace(p.text) for p in Document(str(docx_path)).paragraphs
    ]
    paragraphs = [p for p in paragraphs if p]
    return discover_lesson_numbers(paragraphs)
