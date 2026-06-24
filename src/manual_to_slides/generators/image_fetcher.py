from __future__ import annotations

import hashlib
import os
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

from manual_to_slides.models import SlideContent
from manual_to_slides.utils.text import infer_image_keywords


class ImageFetcher:
    """Download slide images from Pexels or generate polished keyword placeholders."""

    PEXELS_SEARCH_URL = "https://api.pexels.com/v1/search"

    def __init__(self, output_dir: str | Path, api_key: str | None = None) -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.api_key = api_key or os.getenv("PEXELS_API_KEY")

    def attach_images(self, slides: list[SlideContent]) -> None:
        for slide in slides:
            slide.image_path = str(self.fetch_for_slide(slide))

    def fetch_for_slide(self, slide: SlideContent) -> Path:
        keywords = slide.keywords or infer_image_keywords(slide.title, slide.student_text)
        query = " ".join(keywords[:3]) if keywords else slide.title
        safe_name = self._safe_filename(slide.time_block, slide.slide_index, query)
        target = self.output_dir / f"{safe_name}.jpg"

        if target.exists():
            return target

        for keyword in keywords:
            downloaded = self._download_from_pexels(keyword, target)
            if downloaded:
                return downloaded

        downloaded = self._download_from_pexels(query, target)
        if downloaded:
            return downloaded

        return self._create_placeholder(query, target)

    def _download_from_pexels(self, query: str, target: Path) -> Path | None:
        if not self.api_key:
            return None

        try:
            response = requests.get(
                self.PEXELS_SEARCH_URL,
                headers={"Authorization": self.api_key},
                params={"query": query, "per_page": 1, "orientation": "landscape"},
                timeout=20,
            )
            response.raise_for_status()
            payload = response.json()
            photos = payload.get("photos") or []
            if not photos:
                return None

            image_url = photos[0]["src"]["large"]
            image_response = requests.get(image_url, timeout=30)
            image_response.raise_for_status()
            target.write_bytes(image_response.content)
            return target
        except (requests.RequestException, KeyError, TypeError):
            return None

    def _create_placeholder(self, query: str, target: Path) -> Path:
        width, height = 1280, 960
        digest = hashlib.md5(query.encode("utf-8")).hexdigest()
        top = tuple(int(digest[i : i + 2], 16) for i in (0, 2, 4))
        bottom = tuple(min(255, c + 55) for c in top)

        image = Image.new("RGB", (width, height), color=(247, 249, 247))
        draw = ImageDraw.Draw(image)

        for y in range(height):
            ratio = y / max(height - 1, 1)
            color = tuple(int(top[i] * (1 - ratio) + bottom[i] * ratio) for i in range(3))
            draw.line([(0, y), (width, y)], fill=color)

        overlay = Image.new("RGBA", (width, height), (255, 255, 255, 0))
        overlay_draw = ImageDraw.Draw(overlay)
        overlay_draw.rounded_rectangle(
            [(80, 80), (width - 80, height - 80)],
            radius=36,
            fill=(255, 255, 255, 210),
            outline=(45, 106, 79, 255),
            width=4,
        )
        image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
        draw = ImageDraw.Draw(image)

        label = query[:40] + ("…" if len(query) > 40 else "")
        draw.text((140, height // 2 - 36), label, fill=(26, 26, 26))
        draw.text((140, height // 2 + 8), "vocabulary image", fill=(92, 92, 92))

        image.save(target, format="JPEG", quality=92)
        return target

    @staticmethod
    def _safe_filename(time_block: str, slide_index: int, query: str) -> str:
        raw = f"{time_block}_{slide_index}_{query}".lower()
        cleaned = "".join(ch if ch.isalnum() else "_" for ch in raw)
        return cleaned.strip("_")[:80] or "slide_image"
