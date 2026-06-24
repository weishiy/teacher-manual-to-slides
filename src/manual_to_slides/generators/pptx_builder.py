from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from manual_to_slides.generators.slide_format import (
    extract_overview,
    format_time_header,
    split_student_lines,
)
from manual_to_slides.models import Lesson, SlideContent


class PptxBuilder:
    """Match the Foundation sample deck layout with cleaner spacing and typography."""

    TEXT = RGBColor(0x00, 0x00, 0x00)
    MUTED = RGBColor(0x44, 0x54, 0x6A)
    ACCENT = RGBColor(0x44, 0x72, 0xC4)
    IMAGE_BG = RGBColor(0xF3, 0xF6, 0xFB)
    WHITE = RGBColor(0xFF, 0xFF, 0xFF)

    FONT_TITLE = "Calibri Light"
    FONT_HEADER = "Microsoft YaHei"
    FONT_EN = "Arial Narrow"
    FONT_CN = "Microsoft YaHei"

    CENTER_BOX_LEFT = Inches(2.2)
    CENTER_BOX_TOP = Inches(2.35)
    CENTER_BOX_WIDTH = Inches(7.8)

    CONTENT_LEFT = Inches(1.15)
    CONTENT_TOP = Inches(1.2)
    CONTENT_WIDTH = Inches(8.3)
    CONTENT_HEIGHT = Inches(5.7)

    def __init__(self) -> None:
        self.presentation = Presentation()
        self.presentation.slide_width = Inches(13.333)
        self.presentation.slide_height = Inches(7.5)

    def build(self, lesson: Lesson, output_path: str | Path) -> Path:
        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)

        self._add_title_slide(lesson)
        self._add_overview_slide(lesson)

        slide_number = 1
        for block in lesson.time_blocks:
            for slide_content in block.slides:
                self._add_content_slide(slide_content, slide_number, block)
                slide_number += 1

        self.presentation.save(str(output))
        return output

    def _blank_slide(self):
        slide = self.presentation.slides.add_slide(self.presentation.slide_layouts[6])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = self.WHITE
        return slide

    def _style_run(
        self,
        run,
        *,
        size: int,
        bold: bool = False,
        color: RGBColor | None = None,
        font: str | None = None,
    ) -> None:
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color or self.TEXT
        if font:
            run.font.name = font

    def _add_paragraph(
        self,
        text_frame,
        text: str,
        *,
        size: int,
        bold: bool = False,
        color: RGBColor | None = None,
        font: str | None = None,
        align=PP_ALIGN.LEFT,
        space_before: int = 0,
        space_after: int = 0,
        first: bool = False,
    ) -> None:
        paragraph = text_frame.paragraphs[0] if first else text_frame.add_paragraph()
        paragraph.text = text or " "
        paragraph.alignment = align
        paragraph.space_before = Pt(space_before)
        paragraph.space_after = Pt(space_after)
        if paragraph.runs:
            self._style_run(
                paragraph.runs[0],
                size=size,
                bold=bold,
                color=color,
                font=font,
            )

    def _add_title_slide(self, lesson: Lesson) -> None:
        slide = self._blank_slide()
        box = slide.shapes.add_textbox(
            self.CENTER_BOX_LEFT, self.CENTER_BOX_TOP, self.CENTER_BOX_WIDTH, Inches(2.8)
        )
        tf = box.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE

        lines = [
            (f"Lesson {lesson.number} – {lesson.title}", 34, True, self.TEXT, self.FONT_TITLE, 0, 0),
        ]
        for idx, (text, size, bold, color, font, before, after) in enumerate(lines):
            self._add_paragraph(
                tf,
                text,
                size=size,
                bold=bold,
                color=color,
                font=font,
                align=PP_ALIGN.CENTER,
                space_before=before,
                space_after=after,
                first=idx == 0,
            )

        notes = slide.notes_slide.notes_text_frame
        notes.text = "\n".join(
            [
                "Foundation Level · 2 Hours",
                "Subtitle: We learn to say who we are.",
                "Duration: 2 Hours",
                "Level: Foundation",
            ]
        )

    def _add_overview_slide(self, lesson: Lesson) -> None:
        overview = extract_overview(lesson)
        slide = self._blank_slide()
        box = slide.shapes.add_textbox(
            self.CENTER_BOX_LEFT, Inches(2.1), self.CENTER_BOX_WIDTH, Inches(3.2)
        )
        tf = box.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE

        self._add_paragraph(
            tf,
            "今天我们学什么？ — Lesson Goals",
            size=28,
            bold=True,
            font=self.FONT_HEADER,
            align=PP_ALIGN.CENTER,
            first=True,
        )

        notes = slide.notes_slide.notes_text_frame
        notes.text = "\n".join(
            [
                f"目标：{overview['goal']}",
                f"主题：{overview['theme']}",
                f"Subtitle: {overview['subtitle']}",
                f"高频词： {overview['hf_words']}",
            ]
        )

    def _add_content_slide(self, content: SlideContent, slide_number: int, block) -> None:
        slide = self._blank_slide()
        english, _ = split_student_lines(content.student_text)
        has_image = content.image_path and Path(content.image_path).exists()

        box = slide.shapes.add_textbox(
            self.CONTENT_LEFT,
            self.CONTENT_TOP,
            self.CONTENT_WIDTH if has_image else Inches(10.8),
            self.CONTENT_HEIGHT,
        )
        tf = box.text_frame
        tf.word_wrap = True
        tf.clear()

        header = format_time_header(block.start_min, block.end_min, content.title)
        self._add_paragraph(
            tf,
            header,
            size=18,
            bold=True,
            font=self.FONT_HEADER,
            space_after=16,
            first=True,
        )
        self._add_paragraph(tf, " ", size=6, space_after=10, first=False)
        self._add_paragraph(tf, " ", size=6, space_after=12, first=False)

        for idx, line in enumerate(english):
            self._add_paragraph(
                tf,
                line,
                size=32 if len(english) <= 4 else 28,
                bold=False,
                font=self.FONT_EN,
                space_before=8 if idx else 0,
                space_after=14,
                first=False,
            )

        if has_image:
            self._add_image_badge(slide, content.image_path, len(english))

        notes = slide.notes_slide.notes_text_frame
        notes.text = "\n".join(
            [
                f"Time block: {block.label}",
                f"Keywords: {', '.join(content.keywords) if content.keywords else 'n/a'}",
                "",
                content.teacher_notes or "(No teacher notes provided.)",
            ]
        )

    def _add_image_badge(self, slide, image_path: str | Path, line_count: int) -> None:
        """Place a vocabulary image where the sample deck puts speaker icons."""
        top = Inches(2.0 + min(line_count, 4) * 0.15)
        left = Inches(10.15)
        size = Inches(2.35)

        plate = slide.shapes.add_shape(
            MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE, left, top, size, size
        )
        plate.fill.solid()
        plate.fill.fore_color.rgb = self.IMAGE_BG
        plate.line.color.rgb = self.ACCENT
        plate.line.width = Pt(0.75)

        pic = slide.shapes.add_picture(str(image_path), left + Inches(0.12), top + Inches(0.12))
        inner = size - Inches(0.24)
        scale = min(inner / pic.width, inner / pic.height)
        pic.width = int(pic.width * scale)
        pic.height = int(pic.height * scale)
        pic.left = int(left + (size - pic.width) / 2)
        pic.top = int(top + (size - pic.height) / 2)
