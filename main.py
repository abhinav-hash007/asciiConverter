#!/usr/bin/env python3
"""
ascii_art.py — Image → ASCII Art converter.

A single, self-contained engine that turns any raster image into ASCII art.
Supports brightness-ramp rendering, edge-detection ("sketch") mode, color
(ANSI truecolor) output, adjustable resolution, and export to .txt or
a rendered .png.

Author: Abhinav
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps


# ----------------------------------------------------------------------
# Character ramps: ordered dark -> light. Pick your weapon.
# ----------------------------------------------------------------------
CHARSETS = {
    "standard": "@%#*+=-:. ",
    "detailed": "$@B%8&WM#*oahkbdpqwmZO0QLCJUYXzcvunxrjft/\\|()1{}[]?-_+~<>i!lI;:,\"^`'. ",
    "blocks": "█▓▒░ ",
    "binary": "10 ",
    "minimal": "#. ",
}

# Roughly corrects for terminal fonts being taller than they are wide.
DEFAULT_ASPECT_CORRECTION = 0.55


@dataclass
class ConversionConfig:
    width: int = 120
    charset: str = "standard"
    invert: bool = False
    color: bool = False
    edges: bool = False
    aspect_correction: float = DEFAULT_ASPECT_CORRECTION
    brightness_boost: float = 1.0  # >1 brightens, <1 darkens the mapping

    def ramp(self) -> str:
        chars = CHARSETS.get(self.charset, self.charset)  # allow custom string too
        return chars[::-1] if self.invert else chars


class AsciiArtGenerator:
    """Core engine: load an image, resize it, map pixels to characters."""

    def __init__(self, config: Optional[ConversionConfig] = None):
        self.config = config or ConversionConfig()

    # -- image prep ------------------------------------------------
    def _load_image(self, path: str) -> Image.Image:
        try:
            img = Image.open(path)
        except FileNotFoundError:
            raise FileNotFoundError(f"Image not found: {path}")
        except Exception as e:
            raise ValueError(f"Could not open '{path}' as an image: {e}")
        return ImageOps.exif_transpose(img)  # respect camera rotation metadata

    def _resize(self, img: Image.Image) -> Image.Image:
        cfg = self.config
        orig_w, orig_h = img.size
        aspect = orig_h / orig_w
        new_w = cfg.width
        new_h = max(1, round(new_w * aspect * cfg.aspect_correction))
        return img.resize((new_w, new_h), Image.LANCZOS)

    def _prep(self, path: str) -> tuple[Image.Image, Image.Image]:
        """Returns (rgb_image_for_color, grayscale_image_for_mapping)."""
        img = self._load_image(path)
        img = img.convert("RGB")
        img = self._resize(img)

        if self.config.edges:
            gray = img.convert("L").filter(ImageFilter.FIND_EDGES)
            gray = ImageOps.autocontrast(gray)
            # Edge maps are mostly black; invert so edges become visible chars
            gray = ImageOps.invert(gray)
        else:
            gray = img.convert("L")
            if self.config.brightness_boost != 1.0:
                gray = gray.point(lambda p: min(255, int(p * self.config.brightness_boost)))

        return img, gray

    # -- core mapping ------------------------------------------------
    def _pixel_to_char(self, brightness: int, ramp: str) -> str:
        idx = min(len(ramp) - 1, brightness * len(ramp) // 256)
        return ramp[idx]

    def to_text(self, path: str) -> str:
        """Plain ASCII (no color) — good for terminals, files, printing."""
        _, gray = self._prep(path)
        ramp = self.config.ramp()
        w, h = gray.size
        pixels = gray.load()

        lines = []
        for y in range(h):
            row = "".join(self._pixel_to_char(pixels[x, y], ramp) for x in range(w))
            lines.append(row)
        return "\n".join(lines)

    def to_ansi(self, path: str) -> str:
        """Colored ASCII using 24-bit ANSI truecolor escape codes."""
        rgb, gray = self._prep(path)
        ramp = self.config.ramp()
        w, h = gray.size
        gray_px = gray.load()
        rgb_px = rgb.load()

        lines = []
        for y in range(h):
            row_chars = []
            for x in range(w):
                ch = self._pixel_to_char(gray_px[x, y], ramp)
                r, g, b = rgb_px[x, y]
                row_chars.append(f"\033[38;2;{r};{g};{b}m{ch}")
            row_chars.append("\033[0m")  # reset at end of line
            lines.append("".join(row_chars))
        return "\n".join(lines)

    def convert(self, path: str) -> str:
        """Dispatches to color or plain rendering based on config."""
        return self.to_ansi(path) if self.config.color else self.to_text(path)

    # -- export --------------------------------------------------------
    def save_text(self, ascii_str: str, out_path: str) -> None:
        Path(out_path).write_text(ascii_str, encoding="utf-8")

    def render_to_image(
        self,
        path: str,
        out_path: str,
        font_size: int = 10,
        bg=(0, 0, 0),
        fg=(255, 255, 255),
    ) -> None:
        """Renders the plain ASCII text as a PNG, monospace, for sharing."""
        rgb, gray = self._prep(path)
        ramp = self.config.ramp()
        w, h = gray.size
        gray_px = gray.load()
        rgb_px = rgb.load() if self.config.color else None

        try:
            font = ImageFont.truetype("DejaVuSansMono.ttf", font_size)
        except OSError:
            font = ImageFont.load_default()

        char_w = font_size * 0.6
        char_h = font_size

        canvas = Image.new("RGB", (int(w * char_w), int(h * char_h)), bg)
        draw = ImageDraw.Draw(canvas)

        for y in range(h):
            for x in range(w):
                ch = self._pixel_to_char(gray_px[x, y], ramp)
                color = rgb_px[x, y] if rgb_px else fg
                draw.text((x * char_w, y * char_h), ch, fill=color, font=font)

        canvas.save(out_path)


# ----------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="ascii_art.py",
        description="Convert an image into ASCII art — terminal, text file, or PNG.",
    )
    p.add_argument("image", help="Path to the input image (jpg, png, bmp, etc.)")
    p.add_argument("-w", "--width", type=int, default=120, help="Output width in characters (default: 120)")
    p.add_argument(
        "-c", "--charset",
        default="standard",
        help=f"Named ramp {list(CHARSETS.keys())} or a custom string of chars (dark->light)",
    )
    p.add_argument("--invert", action="store_true", help="Invert the brightness ramp")
    p.add_argument("--color", action="store_true", help="Render with ANSI truecolor (terminal only)")
    p.add_argument("--edges", action="store_true", help="Edge-detection 'sketch' mode instead of brightness")
    p.add_argument("--brightness", type=float, default=1.0, help="Brightness multiplier, e.g. 1.2 = brighter")
    p.add_argument("-o", "--output", help="Save output to a .txt file instead of printing")
    p.add_argument("--png", help="Also render the ASCII art as a PNG image to this path")
    p.add_argument("--font-size", type=int, default=10, help="Font size for --png output (default: 10)")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)

    cfg = ConversionConfig(
        width=args.width,
        charset=args.charset,
        invert=args.invert,
        color=args.color,
        edges=args.edges,
        brightness_boost=args.brightness,
    )
    gen = AsciiArtGenerator(cfg)

    try:
        result = gen.convert(args.image)
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    if args.output:
        # Strip ANSI codes before saving to plain text, even in color mode.
        plain = gen.to_text(args.image) if args.color else result
        gen.save_text(plain, args.output)
        print(f"Saved ASCII text to {args.output}")
    else:
        print(result)

    if args.png:
        gen.render_to_image(args.image, args.png, font_size=args.font_size)
        print(f"Saved ASCII image to {args.png}")

    return 0


if __name__ == "__main__":
    sys.exit(main())