"""How many of the team's M3 x 10 screws and M3 nuts the whole box needs, and how many are missing.

python enclosure/src/screw_count.py

Every number comes from the same lists in params.py that the model uses. Keep the sum below SCREWS.limit.
"""
import sys

import layout as L

p = L.p
S, LID, B = p.SCREWS, p.LID, p.SECTION
SEAMS = 4 * len(p.CONCEPT.post_screws)                                 # four wall seams
FLOOR = 2 * len(B.straps) + 4 + len(B.middle_feet)                     # straps, the square strap, middle feet
LIDS, STRIPS = 4 * 2, 2 * len(LID.joint_screws)                        # four screws for each half, then the screws between its two prints
COVER = len(p.COVER.towers) - S.cover_nylon
PLACES = (   # place, metal screws, M3 nuts, also in the empty box of version 1, what the screws hold in
    ("Four wall seams of the box", SEAMS, SEAMS, True, "M3 nuts"),
    ("Floor: straps and middle feet", FLOOR, 0, True, "plastic"),
    ("Lid, four for each half", LIDS, LIDS, True, "M3 nuts"),
    ("Lid, between its two prints", STRIPS, STRIPS, True, "M3 nuts"),
    ("Beam under the lid", 2, 0, True, "plastic"),
    ("Three wall plates", 4 * len(L.wall_openings(p.PLACE)), 0, True, "plastic"),
    ("Display card", len(p.DISPLAY.holes), 0, False, "plastic"),
    ("Two trays", len(B.blocks["left"]) + len(B.blocks["right"]), 0, False, "plastic"),
    ("Relay board", S.relay, 0, False, "plastic"),
    ("Clamps of the Arduino", len(p.MOUNTS.clamps), 0, False, "plastic"),
    ("Cable clips", S.clips, 0, False, "plastic"),
    ("Mains cover", COVER, 0, False, "plastic"),
)
NYLON = (("Aurelia", len(p.AURELIA.holes)), ("AC detector", len(p.MOUNTS.detector)), ("Mains cover, beside the transformer", S.cover_nylon))

if __name__ == "__main__":
    for place, n, nuts, _, into in PLACES:
        print(f"{n:4} screws {nuts or '-':>3} nuts  {place:32} {into}")
    whole, empty, nuts = sum(q[1] for q in PLACES), sum(q[1] for q in PLACES if q[3]), sum(q[2] for q in PLACES)
    bags = -(-max(0, whole - S.have) // S.bag)
    print(f"{whole:4} screws {nuts:3} nuts  in the whole box. {empty} of the screws are in the empty box. At most {S.limit} are allowed")
    for place, n in NYLON:
        print(f"{n:4} nylon screws      {place}")
    print(f"You have {S.have}, so {max(0, whole - S.have)} are missing. Bags of {S.bag} to buy: {bags}. Then {S.have + bags * S.bag - whole} are spare")
    sys.exit(whole > S.limit)
