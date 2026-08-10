from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class SlideContent:
    """One student-facing slide plus teacher notes."""

    title: str
    student_text: str
    teacher_notes: str
    keywords: list[str] = field(default_factory=list)
    time_block: str = ""
    slide_index: int = 0
    image_path: str | None = None
    audio_path: str | None = None


@dataclass(slots=True)
class TimeBlock:
    """A timed section within a lesson (e.g. 0-5 minutes)."""

    label: str
    start_min: int
    end_min: int
    title: str = ""
    slides: list[SlideContent] = field(default_factory=list)


@dataclass(slots=True)
class Lesson:
    """A full lesson extracted from the teacher manual."""

    number: int
    title: str
    time_blocks: list[TimeBlock] = field(default_factory=list)
    theme: str = ""
    subtitle: str = ""
    hf_words: str = ""
    pattern_lines: list[str] = field(default_factory=list)
    source_format: str = "manual"
    slide_lines: list[list[str]] = field(default_factory=list)
    slide_labels: list[str] = field(default_factory=list)

    @property
    def slides(self) -> list[SlideContent]:
        ordered: list[SlideContent] = []
        for block in self.time_blocks:
            ordered.extend(block.slides)
        return ordered
