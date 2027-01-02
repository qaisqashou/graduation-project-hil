"""The second print: everything of the first one that has to hold the team's own screws, and wider pins for the joint.

The team wants its M3 x 10 cross-head screws everywhere, without heat-set inserts. A screw cuts its own thread in a hole of 2.9, the
best one in the team's test (JOINT.thread_hole). In the posts of the display front these holes stand upright. In the joint and in the
wall piece they lie on their side, as in the real box. The corners of both plates have a flat recess for the head of the same screw.

The team finds the tightest pins of the first print (1 dot, 4.7 wide) not tight enough. So three wider ones come along.

The team gets only few appointments at the lab. So parts of the real box that no test can change fill the rest of the plate: the beam, the
blank plate for the rear and a second set of clips. Joint half A3 tests M3 nuts at the same time, in case the screws don't hold in half A2.

cad run enclosure/src/second_print.py                 builds the parts and the four assemblies
cad run enclosure/src/second_print.py files FOLDER    also writes an STL and a STEP file of each part, lying as it prints

Check the assemblies with: cad model interference <id>. Only the screws may cut into the plastic, by 0.05 on each side.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build123d as bd
from cad import model

import beam as B
import joints as K
import test_pieces as P
import test_walls as T
import wall_plates as W

p, L = P.p, W.L


@model
def display_front_2():
    return P.finished(W.lying(W.front_plate(inserts=False)), "display front 2", P.LIGHT)


@model
def joint_half_a_2():
    return P.finished(P.half(K.INSERTS, "A2", K.thread_hole), "joint half A2", P.GREY)


@model
def joint_half_a_3():
    return P.finished(P.half(K.INSERTS, "A3", K.nut_hole), "joint half A3", P.GREY)


@model
def blank_rear_2():
    """Closes the opening for the mains cable while the box is empty."""
    return P.finished(W.lying(W.plate("rear", inserts=False)), "blank plate, rear", P.LIGHT)


@model
def front_together_2():
    return bd.Compound(label="front_together_2", children=T.front_parts(W.front_plate(inserts=False), inserts=False))


@model
def joint_together_2():
    return bd.Compound(label="joint_together_2", children=P.joint_parts(joint_half_a_2().shape, inserts=False))


@model
def joint_together_3():
    """The joint with half A3: both screws end in M3 nuts."""
    places = [(K.DEEP / 2, P.T.joint_screws[0]), (P.T.joint_rib_screw, K.RIB_SCREW)]
    nuts = [P.named(bd.Plane((-p.JOINT.nut_web, v, z), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * K.nut(), f"nut {i + 1}", P.BRASS) for i, (v, z) in enumerate(places)]
    return bd.Compound(label="joint_together_3", children=P.joint_parts(joint_half_a_3().shape, inserts=False) + nuts)


@model
def usb_plate_2():
    return P.finished(W.lying(W.right_plate(inserts=False)), "USB plate 2", P.LIGHT)


@model
def usb_wall_2():
    """A piece of the right wall with its opening and the four screw holes, on a foot. It stands the way the wall prints."""
    _, beyond, foot = P.T.usb_corner
    (w, h), (y, z), X = W.opening("right"), W.middle("right"), L.INSIDE[0]
    more = p.PLATE.edge + beyond
    y0, y1, z0, z1 = y - w / 2 - more, y + w / 2 + more, z - h / 2 - more, z + h / 2 + more
    body = T.wall_piece("right", y0, y1, z0, z1, inserts=False) + P.box(X - foot, X + 0.01, y0, y1, z0, z0 + p.BOX.floor)
    body += [W.plane("right") * c for c in W.print_posts("right", inserts=False)]
    return P.finished(body, "USB wall 2", P.GREY)


@model
def usb_together_2():
    """The new USB plate on the new piece of wall, with four of the team's screws."""
    return bd.Compound(label="usb_together_2", children=[usb_wall_2().shape, P.named(W.plane("right") * W.right_plate(inserts=False), "USB plate 2", P.LIGHT),
                                                         *T.fixings("right", inserts=False)])


DIGIT, FINE = 5.2, 0.6                               # digits on the pins: height, width of a bar


def wider_pin(gap):
    """An alignment pin with its width on top: 48 means 4.8. Hold it upright to read it, the first digit is the upper one."""
    width = f"{10 * (P.J.socket[0] - 2 * gap):.0f}"
    part = K.pin(gap)
    for digit, x in zip(width, (3, -3)):
        part -= P.number(digit, DIGIT, bd.Plane((x, 0, P.J.pin[0]), x_dir=(0, -1, 0)), FINE)
    return P.finished(part, f"pin {width}", P.LIGHT)


@model
def pin_48():
    return wider_pin(P.T.pin_gaps_2[0])


@model
def pin_49():
    return wider_pin(P.T.pin_gaps_2[1])


@model
def pin_50():
    return wider_pin(P.T.pin_gaps_2[2])


WIDER = (pin_48, pin_49, pin_50)
PRINTS = (display_front_2, joint_half_a_2, joint_half_a_3, *WIDER, usb_plate_2, usb_wall_2, blank_rear_2, B.beam)

if __name__ == "__main__":
    if sys.argv[1:2] == ["files"]:
        P.write_files(Path(sys.argv[2]), PRINTS, ())
    else:
        for m in (*PRINTS, front_together_2, joint_together_2, joint_together_3, usb_together_2, B.beam_together):
            m()
