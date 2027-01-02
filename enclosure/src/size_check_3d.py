# /// script
# dependencies = ["pillow"]
# ///
"""3D picture of the size check: simple blocks, not the box design.

cad run enclosure/src/size_check_3d.py      writes enclosure/out/04_visuals/size_check_3d.png
"""
import sys
import tempfile
from pathlib import Path

from cad.blender import load
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blender_kit as K
import layout as L
from volumes import corrected

p, place = L.p, L.p.PLACE
OUT = Path(__file__).resolve().parents[1] / "out/04_visuals/size_check_3d.png"
SIZE = (1800, 1150)


def build():
    """CAD model without its lid. The two mains boards are drawn again, with 220 V in red."""
    with tempfile.TemporaryDirectory() as folder:
        glb = Path(folder) / "size_check.glb"
        corrected().export(str(glb))
        model = load(glb)
    for path, o in model.objects.items():
        if path.split("/")[-1] in ("lid", "beam", "aurelia", "detector"):
            for c in (o, *o.children_recursive):
                c.hide_render = True
    red, green = K.paint("220 V", "#d64541"), K.paint("low voltage", "#4c9a63")
    for b in L.boards(place):
        if b.part not in ("aurelia", "detector") or b.kind in ("support", "wires") or b.name == "solder points":
            continue
        if b.name.startswith("live area"):
            K.box(b.x0, b.x1, b.y0, b.y1, b.z1, b.z1 + 0.5, red)
        else:
            K.box(b.x0, b.x1, b.y0, b.y1, b.z0, b.z1, red if b.kind == "live" else green)


def labels(camera, path):
    """Numbers as in the parts list, placed on the parts."""
    X, Y, Z = L.INSIDE
    top = L.heights(place)[2]
    usb = place.arduino[1] + p.USB.centre
    at = [("1  Aurelia board", place.aurelia[0] + 78, place.aurelia[1] + 82, top + 26),
          ("2  AC detector", place.detector[0] + 28, place.detector[1] + 62, top + 14),
          ("3  Relay board", place.relay[0] + 76, place.relay[1] + 46, top + 19),
          ("4  Arduino with plugs", place.arduino[0] + 45, place.arduino[1] + 27, top + 33),
          ("5  Breadboard", place.breadboard[0] + 92, place.breadboard[1] + 34, 28),
          ("6  Display card, {:g} \u00d7 {:g}".format(*p.DISPLAY.card), place.display[0] + p.DISPLAY.card[0] / 2, -p.BOX.wall, Z / 2 - 12),
          ("7  Mains cable", place.gland, Y - 15, p.MAINS.height + 16),
          ("8  5 V", place.jack[0] + 12, place.jack[1] + 10, p.JACK.height + 12),
          ("USB to the laptop", X + p.BOX.wall + 24, usb, top + p.USB.centre_height)]
    shift = {"USB to the laptop": (115, 38)}   # pixels, away from the 5 V label
    image = Image.open(path).convert("RGB")
    draw = ImageDraw.Draw(image)
    bold = K.font(27, True)
    for text, *point in at:
        dx, dy = shift.get(text, (0, 0))
        x, y = K.on_picture(camera, point, SIZE)
        K.tag(draw, x + dx, y + dy, text, bold)
    draw.text((40, SIZE[1] - 118), "Size check with simple blocks. This is not the box design.", font=bold, fill=K.INK)
    draw.text((40, SIZE[1] - 76), "Red: 220 V.  Lid and beam left out.", font=K.font(27), fill=K.INK)
    image.save(path)


if __name__ == "__main__":
    K.new_scene()
    build()
    cam = K.stage((262, 135, 20), (360, -800, 980), 62, -(p.BOX.floor + 0.2))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    K.render(OUT, SIZE)
    labels(cam, OUT)
    print("wrote", OUT)
