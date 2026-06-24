from __future__ import annotations

import asyncio
import os
from pathlib import Path

import edge_tts

from manual_to_slides.models import SlideContent


class AudioGenerator:
    """Generate per-slide narration audio using edge-tts."""

    def __init__(self, output_dir: str | Path, voice: str | None = None) -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.voice = voice or os.getenv("TTS_VOICE", "en-US-AriaNeural")

    def attach_audio(self, slides: list[SlideContent]) -> None:
        asyncio.run(self._attach_audio_async(slides))

    async def _attach_audio_async(self, slides: list[SlideContent]) -> None:
        for slide in slides:
            slide.audio_path = str(await self.generate_for_slide(slide))

    async def generate_for_slide(self, slide: SlideContent) -> Path:
        filename = self._safe_filename(slide.time_block, slide.slide_index)
        target = self.output_dir / f"{filename}.mp3"
        if target.exists():
            return target

        narration = self._build_narration(slide)
        communicate = edge_tts.Communicate(text=narration, voice=self.voice)
        await communicate.save(str(target))
        return target

    @staticmethod
    def _build_narration(slide: SlideContent) -> str:
        parts = [slide.title]
        if slide.student_text and slide.student_text != slide.title:
            parts.append(slide.student_text)
        return ". ".join(part.strip() for part in parts if part.strip())

    @staticmethod
    def _safe_filename(time_block: str, slide_index: int) -> str:
        raw = f"{time_block}_slide_{slide_index}".lower()
        cleaned = "".join(ch if ch.isalnum() else "_" for ch in raw)
        return cleaned.strip("_")[:80] or "slide_audio"
