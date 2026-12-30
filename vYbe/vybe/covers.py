"""Copertine disegnate qui. Non sono artwork ufficiali e non linkano audio."""
from __future__ import annotations
import hashlib
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from vybe.styles import Style
_FONTS = [
    # macOS
    "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
    "/System/Library/Fonts/Supplemental/Georgia.ttf",
    "/System/Library/Fonts/Supplemental/Times New Roman.ttf",
    "/Library/Fonts/Georgia.ttf",
    # Linux
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSerif.ttf",
    # Windows
    "C:/Windows/Fonts/georgiab.ttf",
    "C:/Windows/Fonts/georgia.ttf",
    "C:/Windows/Fonts/timesbd.ttf",
    "C:/Windows/Fonts/times.ttf",
]
def _rgb(value: str) -> tuple[int, int, int]:
    raw = value.removeprefix("#")
    return int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16)
def _font(size: int) -> ImageFont.ImageFont:
    for candidate in _FONTS:
        if Path(candidate).is_file():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()
def _gradient(size: int, colors: tuple[str, str, str]) -> Image.Image:
    strip = Image.new("RGB", (1, size))
    pixels = strip.load()
    stops = [_rgb(color) for color in colors]
    segments = len(stops) - 1
    for y in range(size):
        t = y / (size - 1)
        index = min(int(t * segments), segments - 1)
        local = t * segments - index
        left, right = stops[index], stops[index + 1]
        pixels[0, y] = tuple(int(left[channel] + (right[channel] - left[channel]) * local) for channel in range(3))
    return strip.resize((size, size), Image.Resampling.BILINEAR)
def paint_cover(dest: Path, title: str, style: Style) -> Path:
    """Disegna una copertina originale, diversa per titolo e stile."""
    size = 900
    digest = hashlib.sha256(f"{style.key}:{title}".encode("utf-8")).digest()
    base = _gradient(size, style.colors).convert("RGBA")
    overlay = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    accent = _rgb(style.accent)
    cream = _rgb("#f4efe6")
    radius = 180 + digest[0] % 160
    cx = 80 + digest[1] % 520
    cy = 40 + digest[2] % 380
    draw.ellipse((cx, cy, cx + radius, cy + radius), fill=(*accent, 78))
    band_y = 460 + digest[3] % 80
    draw.polygon(
        [(0, band_y), (size, band_y - 120), (size, band_y - 40), (0, band_y + 80)],
        fill=(*cream, 28),
    )
    draw.rounded_rectangle((36, 36, size - 36, size - 36), radius=48, outline=(*cream, 70), width=3)
    letter = (title.strip()[:1] or "v").upper()
    monogram = _font(280)
    box = draw.textbbox((0, 0), letter, font=monogram)
    draw.text(
        ((size - (box[2] - box[0])) / 2, 210),
        letter,
        font=monogram,
        fill=(*cream, 230),
    )
    label = title.strip() or "Senza titolo"
    if len(label) > 28:
        label = label[:27].rstrip() + "…"
    small = _font(42)
    draw.text((72, 760), label, font=small, fill=(*cream, 235))
    draw.text((72, 818), style.name.upper(), font=_font(22), fill=(*accent, 230))
    image = Image.alpha_composite(base, overlay).convert("RGB")
    dest.parent.mkdir(parents=True, exist_ok=True)
    image.save(dest, "PNG")
    return dest
def import_photo(src: Path, dest: Path) -> Path:
    """Copia una foto tua, la riduce e toglie i metadati."""
    with Image.open(src) as incoming:
        image = incoming.convert("RGB")
        image.thumbnail((1200, 1200), Image.Resampling.LANCZOS)
        dest.parent.mkdir(parents=True, exist_ok=True)
        image.save(dest, "PNG")
    return dest