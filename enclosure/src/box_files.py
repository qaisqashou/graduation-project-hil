"""Writes the files of every part of the real box, lying on the bed the way it prints: STL for the slicer, STEP for CAD, 3MF for both.

cad run enclosure/src/box_files.py [NAME ...]       into out/01_version1_empty/parts and out/02_version2_fitted/parts; without a name: all
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build123d as bd

import box_lid as D
import box_shell as B
import cover as C
import second_print as N
import trays as R

OUT = Path(__file__).resolve().parents[1] / "out"
EMPTY, FITTED = OUT / "01_version1_empty/parts", OUT / "02_version2_fitted/parts"
AS_IT_IS, UPSIDE_DOWN, TURNED = bd.Rot(), bd.Rot(180, 0, 0), bd.Rot(0, 0, 90)
# part: how it is turned for the printer, and a zone with a setting of its own: a tray is solid there, a lid gets the direction of its lines
V1 = {**{m: (AS_IT_IS, None) for m in (*B.SECTIONS.values(), B.strap, B.strap_square, B.foot_middle, B.foot_corner, B.blank_right, *N.WIDER)},
      **{m: (UPSIDE_DOWN, {D.lid_rear_left: D.lines_rear_left, D.lid_rear_right: D.lines_rear_right}.get(m)) for m in D.LIDS.values()}}
V2 = {R.tray_right: (TURNED, R.solid_right), R.tray_left: (TURNED, R.solid_left), C.mains_cover: (UPSIDE_DOWN, None), C.gland_plate: (AS_IT_IS, None),
      B.tray_leg: (AS_IT_IS, None), **{m: (UPSIDE_DOWN, None) for m in R.CLAMPS}}


def write(part, turn, zone, folder):
    folder.mkdir(parents=True, exist_ok=True)
    shape = turn * part().shape
    low = shape.bounding_box().min
    place = bd.Pos(-low.X, -low.Y, -low.Z)
    shape = place * shape
    shape.label = part.__name__
    bd.export_stl(shape, str(folder / f"{part.__name__}.stl"), tolerance=0.01, angular_tolerance=0.15)
    if zone:
        bd.export_stl(place * turn * zone().shape, str(folder / f"{zone.__name__}.stl"), tolerance=0.01, angular_tolerance=0.15)
    bd.export_step(shape, str(folder / f"{part.__name__}.step"))
    mesh = bd.Mesher()
    mesh.add_shape(shape, linear_deflection=0.01, angular_deflection=0.15)
    mesh.write(str(folder / f"{part.__name__}.3mf"))
    size = shape.bounding_box().size
    print(f"{part.__name__:18} {size.X:6.1f} × {size.Y:5.1f} × {size.Z:5.1f}   {shape.volume / 1000:6.1f} cm³   corner {low.X:.2f} {low.Y:.2f} {low.Z:.2f}", flush=True)


if __name__ == "__main__":
    for group, folder in ((V1, EMPTY), (V2, FITTED)):
        for part, (turn, zone) in group.items():
            if not sys.argv[1:] or part.__name__ in sys.argv[1:]:
                write(part, turn, zone, folder)
