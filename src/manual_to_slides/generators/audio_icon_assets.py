from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ASSETS_DIR = Path(__file__).resolve().parents[3] / "data" / "assets"
NORMAL_POSTER = ASSETS_DIR / "audio_icon_normal.png"
SLOW_POSTER = ASSETS_DIR / "audio_icon_slow.png"

_EMOJI_FONT_CANDIDATES = (
    Path(r"C:\Windows\Fonts\seguiemj.ttf"),
    Path(r"C:\Windows\Fonts\Segoe UI Emoji.ttf"),
    Path("/System/Library/Fonts/Apple Color Emoji.ttc"),
    Path("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"),
)


def _emoji_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in _EMOJI_FONT_CANDIDATES:
        if path.exists():
            try:
                return ImageFont.truetype(str(path), size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _render_emoji_poster(emoji: str, target: Path, *, size: int = 72) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    draw = ImageDraw.Draw(image)
    font = _emoji_font(int(size * 0.78))
    bbox = draw.textbbox((0, 0), emoji, font=font)
    width = bbox[2] - bbox[0]
    height = bbox[3] - bbox[1]
    draw.text(
        ((size - width) / 2 - bbox[0], (size - height) / 2 - bbox[1]),
        emoji,
        font=font,
        embedded_color=True,
    )
    image.save(target, format="PNG")
    return target


def ensure_emoji_posters(
    assets_dir: Path | None = None,
    *,
    regenerate: bool = False,
) -> tuple[Path, Path]:
    """Return 🔊 and 🐢 PNG posters for clickable audio icons."""
    assets_dir = assets_dir or ASSETS_DIR
    normal = assets_dir / "audio_icon_normal.png"
    slow = assets_dir / "audio_icon_slow.png"
    if regenerate or not normal.exists() or not slow.exists():
        _render_emoji_poster("🔊", normal)
        _render_emoji_poster("🐢", slow)
    return normal, slow


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    normal, slow = ensure_emoji_posters(regenerate=True)
    print(normal)
    print(slow)
