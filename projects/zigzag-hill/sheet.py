"""Tile probe frames into labelled contact sheets. Usage: sheet.py FRAMES_DIR OUT_PREFIX [cols] [thumb_width]"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

src, prefix = Path(sys.argv[1]), sys.argv[2]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 6
tw = int(sys.argv[4]) if len(sys.argv) > 4 else 270
files = sorted(src.glob("frame-*.png"))
per = cols * 3
for page in range(0, len(files), per):
    chunk = files[page: page + per]
    first = Image.open(chunk[0])
    th = round(first.height * tw / first.width)
    rows = (len(chunk) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * (th + 18)), "black")
    d = ImageDraw.Draw(sheet)
    for i, f in enumerate(chunk):
        im = Image.open(f).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        x, y = (i % cols) * tw, (i // cols) * (th + 18)
        sheet.paste(im, (x, y + 18))
        frame = int(f.stem.split("-")[1])
        d.text((x + 4, y + 3), f"{frame / 30:.2f}s", fill="yellow")
    sheet.save(f"{prefix}-{page // per:02}.jpg", quality=86)
