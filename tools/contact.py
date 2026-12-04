"""Contact sheet from PNG frames: python contact.py <folder with PNGs> <out.png> [columns] [thumb width]"""
import sys, pathlib
from PIL import Image, ImageDraw
d = pathlib.Path(sys.argv[1]); out = sys.argv[2]; cols = int(sys.argv[3]) if len(sys.argv) > 3 else 8; w = int(sys.argv[4]) if len(sys.argv) > 4 else 240
fs = sorted(d.glob('*.png'))
if not fs: sys.exit(f"No PNG files in {d}")
im0 = Image.open(fs[0]); h = round(w * im0.height / im0.width)
rows = (len(fs) + cols - 1) // cols
sheet = Image.new('RGB', (cols * (w + 4), rows * (h + 20)), 'gray')
for i, f in enumerate(fs):
    x = (i % cols) * (w + 4); y = (i // cols) * (h + 20)
    sheet.paste(Image.open(f).convert('RGB').resize((w, h)), (x, y + 18))
    ImageDraw.Draw(sheet).text((x + 4, y + 3), f.stem.replace('s_', ''), fill='white')
sheet.save(out)
print(out)
