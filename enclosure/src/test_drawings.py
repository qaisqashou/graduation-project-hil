# /// script
# dependencies = ["pymupdf"]
# ///
"""Drawings of tests 4 and 6: the USB wall, a section with the plug in place, and the display front with its three sizes.

cad run enclosure/src/test_drawings.py      writes test_prints_2.pdf, usb_section.png and display_sizes.png into out/04_visuals

It needs a running CAD server. Every size in the drawings is measured on the model, so they follow params.py.
A section is the model cut in two and seen from the cut side. The cut faces get the colour of their part.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build123d as bd
import matplotlib
import pymupdf
from cad.eng_drawing import Sheet, eng_drawing

import test_walls as T
import wall_plates as W

p, L, bar, rod = T.p, T.L, T.bar, T.rod
U, F, D, P, J, WALL = p.USB, p.FRONT, p.DISPLAY, p.PLATE, p.JOINT, p.BOX.wall
OUT = Path(__file__).resolve().parents[1] / "out/04_visuals"
MM = 72 / 25.4                                           # PDF points per millimetre
matplotlib.rcParams["savefig.facecolor"] = "none"        # no white background, so the colours can go under the lines
COLORED = []                                             # (page, view, [(cut face, colour)])
FILL = {"USB corner": "#c5ccd4", "front wall": "#c5ccd4", "USB plate": "#f3d9a4", "display front": "#f3d9a4", "Arduino Mega": "#9fcbd6",
        "display card": "#a9cfae", "USB plug": "#a7adb5", "push pin": "#e59a92"}


def sheet(title, part, notes):
    return Sheet("A3", scale=2, title=title, part_number=part, material="PLA", text_height=3.0, notes=notes)


def section(page, number, parts, plane, keep, name, **where):
    """A view of an assembly that is cut in two, with coloured cut faces."""
    halves, faces = [], []
    for part in parts:
        half = part & keep
        if half:
            halves += half.solids()
            paint = next((c for name, c in FILL.items() if part.label.startswith(name)), "#e3e6ea")
            faces += [(face, paint) for face in bd.section(part, section_by=plane).faces()]
    view = page.view(bd.Compound(children=halves), name, hidden=False, centre_marks=False, **where)
    COLORED.append((number, view, faces))
    return view


# ------------------------------------------------------------------ 1 the USB plate and the wall behind it
def usb_wall():
    y0, y1, z0, z1 = L.wall_openings(p.PLACE)["right"]
    x, out, e, s = T.X + WALL, T.X + WALL + P.out, P.edge, P.edge - P.screw_edge
    y, z = p.PLACE.arduino[1] + U.centre, T.TOP + U.centre_height
    (w, h), (bw, bh), (high, long, apart) = U.opening, U.plug_body, P.tie
    page = sheet("USB PLATE AND THE WALL BEHIND IT", "TEST 4", [
        f"THE OPENING LEAVES {(w - bw) / 2:g} FREE ON EACH SIDE OF THE LARGEST PLUG THAT THE USB STANDARD ALLOWS ({bw:g} x {bh:g}).",
        "THE SMALL CIRCLE MARKS THE MIDDLE OF THE 5 V JACK. ITS HOLE COMES WHEN THE JACK IS CHOSEN.",
        "THE WALL IS DRAWN FROM THE FLOOR TO THE LID, WITHOUT THE THIN POST THAT YOU CUT OUT AFTER PRINTING."])
    place, middle = W.plane("right"), (z0 + z1) / 2
    face = page.view(place * W.right_plate(), "right", at=(118, 188), label="plate from outside", hidden=False)
    face.overall()
    face.dim((out, y0 - s, z1 + s), (out, y1 + s, z1 + s))
    beside = 2 * (y1 + e - y - w / 2)                     # from the opening to the edge of the plate, on paper
    face.dim((out, y + w / 2, z - h / 2), (out, y + w / 2, z + h / 2), offset=beside + 10)
    face.dim((out, y + w / 2, z0 - e), (out, y + w / 2, z), offset=beside + 21, orientation="v")
    face.dim((out, y1 + s, z0 - s), (out, y1 + s, z1 + s), offset=2 * (e - s) + 32)
    face.dim((out, y - w / 2, z - h / 2), (out, y + w / 2, z - h / 2), offset=-61)
    face.dim((out, y, z - h / 2), (out, y1 + e, z - h / 2), offset=-50)
    face.note(f"4x {J.hole:g} COUNTERSUNK {P.sink:g} x 90 DEG", (out, y0 - s, z0 - s), offset=(14, -31))
    face.note(f"2 SLOTS {long:g} x {high:g}, {apart:g} APART", (out, y0 - s, middle - apart / 2), offset=(12, -14))
    side = page.view(place * W.right_plate(), "front", at=(256, 188), label="side", hidden=False, centre_marks=False)
    side.dim((x, y, z1 + e), (out, y, z1 + e), offset=10)
    more = 14
    back = page.view(T.wall_piece("right", y0 - more, y1 + more, 0, L.INSIDE[2]), "right", at=(339, 175),
                     label="wall of the box from outside 1:1", hidden=False, scale=1)
    back.dim((x, y0, z1), (x, y1, z1), offset=46)
    back.dim((x, y0, z0), (x, y0, z1), offset=-22)
    back.dim((x, y1, 0), (x, y1, z0), offset=21)
    back.dim((x, y1 + more, 0), (x, y1 + more, L.INSIDE[2]), offset=17)
    back.note(f"4x {J.insert_hole:g} WIDE, {J.insert_depth:g} DEEP, FOR INSERTS", (x, y0 - s, z0 - s), offset=(6, -12))
    back.note(f"GROOVE, {P.tie_groove[0]:g} DEEP", (x, y0 - s, middle), offset=(8, -4))
    return page


# ------------------------------------------------------------------ 2 section through the plug
def usb_section():
    y, z = p.PLACE.arduino[1] + U.centre, T.TOP + U.centre_height
    socket, inner, wall = T.AX + T.A.size[0] + U.out, T.X, T.X + WALL
    out, plug = wall + P.out, socket + U.plug_gap
    (_, h), (_, bh), end = U.opening, U.plug_body, plug + U.plug_length
    page = sheet("SECTION THROUGH THE USB PLUG", "TEST 4", [
        "CUT THROUGH THE MIDDLE OF THE SOCKET AND SEEN FROM THE FRONT OF THE BOX. COLOURED PARTS ARE CUT.",
        "THE PLUG IS THE LARGEST ONE THAT THE USB STANDARD ALLOWS. ITS METAL END IS LEFT OUT.",
        f"THE HEIGHT OF THE SOCKET, {U.centre_height:g} ABOVE THE BOARD, IS ASSUMED. TEST 4 SETTLES IT.",
        f"TRAY AND WALL ARE ONE PIECE IN THE TEST PRINT ONLY. IN THE BOX THE TRAY SITS {T.LOW:g} ABOVE THE FLOOR."])
    keep = bd.Pos(inner, y + 100, 40) * bd.Box(400, 200, 200)
    view = section(page, 1, T.usb_together().shape.children, bd.Plane((0, y, 0), z_dir=(0, 1, 0)), keep, "front",
                   at=(195, 175), label="section 2:1")
    top = z + bh / 2
    for a, b in ((socket, inner), (inner, wall), (wall, out)):
        view.dim((a, y, z + 5), (b, y, z + 5), offset=72)
    view.dim((out, y, top), (end, y, top), offset=61, text=f"ABOUT {end - out:.0f}, FOR YOUR FINGERS")
    view.dim((end, y, top - bh), (end, y, top), offset=14)
    view.dim((end, y, z - h / 2), (end, y, z + h / 2), offset=25)
    view.dim((end, y, T.LOW), (end, y, z), offset=36)
    view.note("WALL", (inner + 2, y, 63), offset=(-22, 6))
    view.note("PLATE", (out - 1, y, 24), offset=(14, -8))
    view.note("PLUG", (out + 20, y, z), offset=(6, 24))
    view.note("USB SOCKET", (socket - 14, y, z + 3), offset=(-24, 26))
    view.note("ARDUINO BOARD", (T.START + 12, y, T.TOP - 0.8), offset=(-24, 40))
    view.note("RAIL, SOLID PLASTIC", (T.START + 8, y, T.TRAY + 6), offset=(10, -4))
    view.note("PAD", (T.AX + 45, y, T.RAIL + 2), offset=(2, 0.5))
    view.note("TRAY", (T.START + 4, y, T.LOW + 2), offset=(-14, -10))
    return page


# ------------------------------------------------------------------ 3 display front
def display_front():
    (ow, oh), (w, h), b, (a0, a1, b0, b1) = W.opening("front"), F.window, F.bevel, D.glass
    (gu, gv), (gw, gh), pin = W.glass_centre(), (a1 - a0, b1 - b0), F.pin[0]
    pw, ph = ow + 2 * P.edge, oh + 2 * P.edge
    page = sheet("DISPLAY FRONT", "TEST 6", [
        f"VISIBLE GLASS {gw:g} x {gh:g} (BLUE).",
        f"CUT-OUT IN THE PLATE {w:g} x {h:g} (LIGHT YELLOW). IT GETS WIDER TO THE OUTSIDE: {w + 2 * b:g} x {h + 2 * b:g} (ORANGE).",
        f"REAR POCKET: THE OPENING IN THE WALL BEHIND THE PLATE {ow:g} x {oh:g} (GREY). THE WHOLE CARD ({D.card[0]:g} x {D.card[1]:g}) GOES THROUGH IT.",
        f"FRONT PLATE {pw:g} x {ph:g}. ITS EDGE LIES ON THE WALL.",
        f"FOUR PUSH PINS, {pin:g} WIDE AND {D.buttons[1][0] - D.buttons[0][0]:g} APART (RED).",
        "PROVISIONAL: THE FINAL PLATE WAITS FOR YOUR CHOICE OF THE WINDOW. HEIGHTS IN THE SECTION ARE PHOTO ESTIMATES."])

    def layer(wide, tall, u, v, n, paint):
        return bar(u - wide / 2, u + wide / 2, v - tall / 2, v + tall / 2, n, n + 1), paint
    layers = [layer(pw, ph, 0, 0, 0, "#ffffff"), layer(ow, oh, 0, 0, 1, "#d5dae0"), layer(w + 2 * b, h + 2 * b, gu, gv, 2, "#f0b968"),
              layer(w, h, gu, gv, 3, "#fdeec4"), layer(gw, gh, gu, gv, 4, "#7ba6e8")]
    layers += [(rod(*W.on_card(x, y), pin / 2, 2, 3), "#e08a80") for x, y in D.buttons]
    sizes = page.view(bd.Compound(children=[s for s, _ in layers]), "top", at=(130, 200), label="the sizes, seen from outside 1.5:1",
                      hidden=False, centre_marks=False, scale=1.5)
    COLORED.append((2, sizes, [(s.faces().sort_by(bd.Axis.Z)[-1], c) for s, c in layers]))
    sizes.overall()
    for number, (u, v), offset in (("1", (gu, gv), (4, 2)), ("2", (gu + w / 2 + 1, gv - 4), (8, 4)), ("3", (-ow / 2 + 6, -oh / 2 + 4), (4, 2)),
                                   ("4", (-pw / 2 + 4, -ph / 2 + 3), (4, 0.5)), ("5", W.on_card(*D.buttons[3]), (12, 5))):
        sizes.note(number, (u, v, 5), offset=offset)

    x, y = D.buttons[1]                                   # the section runs through the second button
    at = p.PLACE.display[0] + x
    keep = bd.Pos(at - 100, 0, 40) * bd.Box(200, 200, 200)
    step = T.fitting_step()
    cut = section(page, 2, T.front_together().shape.children, bd.Plane((at, 0, 0), z_dir=(1, 0, 0)), keep, "right",
                  at=(330, 172), label="section through a button 2:1")
    back, card = -WALL, F.stand - WALL                    # y of the back of the plate and of the front of the card
    middle = L.wall_openings(p.PLACE)["front"]
    top = middle[3] + P.edge
    cut.dim((at, back, top), (at, card, top), offset=22, orientation="h")
    cut.dim((at, back - P.out, top), (at, back, top), offset=22, orientation="h")
    pz, frame = L.on_front(p.PLACE, x, y)[1], card - D.heights.frame
    play = F.stand - F.collar[1] - F.disc_steps[step] - D.heights.buttons
    cut.note(f"{frame - back:.1f} FREE", (at, frame - 0.5, L.on_front(p.PLACE, x, D.frame[2] + 1)[1]), offset=(34, 22))
    cut.note(f"PIN {step + 1}: {play:.1f} PLAY", (at, card - D.heights.buttons - 0.1, pz), offset=(38, -20))
    cut.note("PLATE", (at, back - 1.5, top - 4), offset=(-14, 4))
    cut.note("PUSH PIN", (at, back - 3, pz), offset=(-14, -12))
    cut.note("WALL", (at, back + 2, middle[2] - 5), offset=(-20, -6))
    cut.note("DISPLAY CARD", (at, card + 0.8, L.on_front(p.PLACE, x, 34)[1]), offset=(16, -2))
    return page


def color(pdf):
    """Lay the coloured faces under the lines."""
    for number, view, faces in COLORED:
        page, room = pdf[number], view.shape.bounding_box().center()
        k = (view.scale or 2) * MM
        axes = {"front": lambda v: (v.X - room.X, v.Z - room.Z), "right": lambda v: (v.Y - room.Y, v.Z - room.Z),
                "top": lambda v: (v.X - room.X, v.Y - room.Y)}[view.name]
        for face, paint in reversed(faces):              # overlay=False puts each one below the last, so the front one comes first
            shape = page.new_shape()
            for wire in (face.outer_wire(), *face.inner_wires()):
                points = [axes(edge.position_at(t / 12)) for edge in wire.order_edges() for t in range(12)]
                shape.draw_polyline([(view.at[0] * MM + u * k, page.rect.height - view.at[1] * MM - v * k) for u, v in points])
            rgb = [int(paint[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            shape.finish(fill=rgb, color=None, even_odd=True, closePath=True)
            shape.commit(overlay=False)


@eng_drawing(out="../out/04_visuals/test_prints_2.pdf")
def test_prints_2():
    return [usb_wall(), usb_section(), display_front()]


if __name__ == "__main__":
    drawing = pymupdf.open(test_prints_2()[0])
    color(drawing)
    drawing.saveIncr()
    for number, name in ((1, "usb_section"), (2, "display_sizes")):       # for the guide: the page without its title block
        page = drawing[number]
        room = pymupdf.Rect(10.5 * MM, 12 * MM, page.rect.width - 10.5 * MM, page.rect.height - 51 * MM)
        page.get_pixmap(dpi=110, clip=room).save(OUT / f"{name}.png")
        print("wrote", OUT / f"{name}.png")
