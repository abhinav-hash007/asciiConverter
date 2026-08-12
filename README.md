# ASCII Art Generator

Turn any image into ASCII art — terminal output, plain text file, or a rendered PNG.
Single-file, dependency-light (just Pillow), fully CLI-driven.

## Install

```bash
pip install -r requirements.txt
```

## Quick start

```bash
python3 ascii_art.py photo.jpg
```

Prints ASCII art straight to your terminal using a 120-character-wide default.

## Features

- **5 built-in character ramps** — `standard`, `detailed`, `blocks`, `binary`, `minimal` — or pass your own custom string.
- **Color mode** — 24-bit ANSI truecolor output, so the ASCII art keeps the original image's colors in a compatible terminal.
- **Edge-detection mode** — a "sketch" look instead of brightness shading.
- **Aspect-ratio correction** — compensates for terminal fonts being taller than wide, so circles stay circles.
- **Brightness control** — brighten or darken the mapping without touching the source image.
- **Export to `.txt` or `.png`** — save the result as plain text, or render it as an actual image (great for sharing).

## Usage

```bash
python3 ascii_art.py <image> [options]
```

| Flag | Description |
|---|---|
| `-w, --width N` | Output width in characters (default: 120) |
| `-c, --charset NAME` | `standard`, `detailed`, `blocks`, `binary`, `minimal`, or a custom string |
| `--invert` | Flip the brightness ramp |
| `--color` | ANSI truecolor output (terminal only) |
| `--edges` | Edge-detection sketch mode |
| `--brightness N` | Brightness multiplier, e.g. `1.3` |
| `-o, --output FILE` | Save as plain text instead of printing |
| `--png FILE` | Also render the art as a PNG |
| `--font-size N` | Font size used for `--png` output |

## Examples

```bash
# Big, detailed terminal render
python3 ascii_art.py cat.jpg -w 200 -c detailed

# Colorful block-art in the terminal
python3 ascii_art.py sunset.jpg --color -c blocks

# Sketch mode saved as an image
python3 ascii_art.py portrait.jpg --edges --png sketch.png

# Save clean text output for sharing / printing
python3 ascii_art.py logo.png -w 100 -o logo_ascii.txt
```

## How it works (short version)

1. Load the image, auto-correct EXIF rotation, convert to RGB.
2. Resize to the target character width, squashing height by ~0.55x to
   compensate for monospace font cells being taller than wide.
3. Convert to grayscale (or run edge detection) to get a brightness value per "pixel".
4. Map each brightness value (0–255) onto a character ramp — dark brightness → dense
   character (`@`), bright → sparse character (space).
5. Optionally tag each character with its original RGB color as an ANSI escape code.

## Project structure

```
ascii_art_gen/
├── ascii_art.py       # Core engine + CLI (everything lives here)
├── requirements.txt
└── README.md
```

## Notes

- `--color` output only looks right in terminals that support 24-bit ANSI color
  (most modern terminals do — GNOME Terminal, Konsole, iTerm2, Windows Terminal).
- `--png` falls back to Pillow's default bitmap font if `DejaVuSansMono` isn't
  installed on your system — still works, just less crisp.
