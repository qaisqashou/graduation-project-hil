# /// script
# dependencies = ["pillow", "numpy"]
# ///
"""The plate with all test pieces, seen from above, with a name on every piece.

cad run enclosure/src/test_pictures_all.py FOLDER        writes out/04_visuals/all_tests.png

FOLDER holds the STL files that test_pieces.py and test_walls.py wrote. For a quick look, add the number of samples and a file name.
"""
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blender_kit as K
from test_pictures import on_bed, p

OUT = Path(__file__).resolve().parents[1] / "out/04_visuals/all_tests.png"
SIZE, TOP, FOOT = (1600, 1480), 150, 84
TESTS = {"1": ("Joint", "#5f86b3"), "2": ("Inserts", "#d08a3c"), "3": ("Drill rail and clips", "#5a9a78"),
         "4": ("USB corner", "#c56b6b"), "5": ("Cable gland", "#c8b14e"), "6": ("Display", "#8d79b8")}
BELONGS = {"joint": "1", "pin": "1", "insert": "2", "tray": "3", "clip": "3", "usb": "4", "blank": "4", "rear": "5", "display": "6", "push": "6"}
# text, the point it shows (x, y, z on the bed), and where the text goes. Without a point the text lies on the piece.
LABELS = [("6  Display front, face down", None, (68, 191)), ("5  Rear plate", None, (45, 107)), ("4  Blank plate", None, (209, 224)),
          ("4  USB plate", None, (196, 144)), ("4  USB corner", None, (205, 97)), ("3  Tray piece with rail", None, (129, 118)),
          ("2  Insert block", (143, 165, 22), (148, 198)), ("3  Tie base", (100, 135.5, 10), (97.5, 152)), ("3  Jumper clip", (137, 133, 10), (130, 152)),
          ("3  Flat cable clip", (135, 63, 10), (159, 64)), ("1  Half A", (160, 24, 53), (160, 7)), ("1  Half B", (202, 24, 53), (202, 7)),
          ("1  Eight pins", (107, 22, 3.6), (110, 7)), ("6  Sixteen push pins", (51, 24, 3), (51, 7))]


def picture(parts, samples):
    K.new_scene()
    paint = {k: K.paint(f"PLA {k}", c, 0.5, soft_edge=0.25) for k, (_, c) in TESTS.items()}
    on_bed(parts, p.TEST.plate_all, lambda name: paint[BELONGS[name.split("_")[0]]])
    K.box(0, p.PRINTER.bed[0], 0, p.PRINTER.bed[1], -2, -0.02, K.paint("bed", "#3b4048", 0.8))
    camera = K.stage((128, 124, 0), (0, -170, 980), 116, -2, 0.7, plain=True)
    with tempfile.TemporaryDirectory() as folder:
        K.render(Path(folder) / "bed.png", SIZE, samples)
        out = K.on_color(Path(folder) / "bed.png")
    draw, face = ImageDraw.Draw(out), K.font(23, True)
    at = lambda point: K.on_picture(camera, point, SIZE)
    for text, point, place in LABELS:
        x, y = at((*place, 3))
        if point:
            a, b = at(point)
            draw.line((a, b, x, y), fill="white", width=5)
            draw.line((a, b, x, y), fill=K.INK, width=2)
            draw.ellipse((a - 5, b - 5, a + 5, b + 5), fill=K.INK, outline="white")
        K.tag(draw, x, y, text, face)
    draw.text(at((128, -6, 0)), "Front of the printer", font=K.font(23), anchor="mm", fill="#59636f")
    return out


def sheet(parts, samples):
    out = Image.new("RGB", (SIZE[0], TOP + SIZE[1] + FOOT), "white")
    draw = ImageDraw.Draw(out)
    draw.text((40, 26), "ALL TEST PRINTS   36 pieces on one plate", font=K.font(42, True), fill=K.INK)
    draw.text((40, 92), "Computer picture, not a photo. The colours only show which test a piece belongs to: you print everything in one colour.",
              font=K.font(25), fill="#59636f")
    out.paste(picture(parts, samples), (0, TOP))
    x, y, face = 40, TOP + SIZE[1] + FOOT // 2, K.font(25, True)
    for number, (name, color) in TESTS.items():
        draw.rounded_rectangle((x, y - 15, x + 30, y + 15), 6, fill=color)
        text = f"{number}  {name}"
        draw.text((x + 42, y), text, font=face, anchor="lm", fill=K.INK)
        x += 42 + draw.textlength(text, font=face) + 44
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    file = Path(sys.argv[3]) if len(sys.argv) > 3 else OUT
    sheet(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 64).save(file)
    print("wrote", file)
