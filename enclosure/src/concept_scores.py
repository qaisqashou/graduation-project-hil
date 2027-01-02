"""Score the shells and the layouts of Phase 2 and test how stable the result is.

python enclosure/src/concept_scores.py       reads the JSON files in out/05_guide, writes concept_scores.json there

A shell that breaks a must-have is out: every part must fit the printer, and no seam may run through the display.
Scores run from 1 to 5. Where we have a number, the score comes from it: a straight line between a value that earns 5
and a value that earns 1. The other scores are our own judgement and marked so. The limits and weights are assumed.
"""
import json
from pathlib import Path

from shell_numbers import concept, p, seams

OUT = Path(__file__).resolve().parents[1] / "out/05_guide"
SHELLS = json.loads((OUT / "concept_numbers.json").read_text(encoding="utf-8"))
LAYOUTS = json.loads((OUT / "layout_numbers.json").read_text(encoding="utf-8"))
SHELL_WEIGHTS = {"safety": 25, "strength": 20, "reliability": 15, "printability": 12, "servicing": 10, "looks": 8, "cost": 5, "material": 5}
LAYOUT_WEIGHTS = {"distance from mains": 25, "cable length": 15, "connector access": 12, "cooling": 12, "servicing": 10,
                  "mounting strength": 8, "assembly": 8, "lid clearance": 5, "free space": 5}


def broken_rules():
    """Must-haves: a shell that breaks one is out, whatever its score."""
    out = {}
    for key, n in SHELLS.items():
        s = concept(key)
        x0 = s.place.display[0]
        x1, half = x0 + p.DISPLAY.card[0], p.BOX.seam_post[0] / 2
        if n["failed"]:
            out[key] = "a part doesn't fit the printer"
        elif any(x0 < c - s.wall + half and c - s.wall - half < x1 for c in s.base_x):
            out[key] = "a seam runs through the display"
    return out


def line(value, five, one):
    """5 at the first limit, 1 at the second, a straight line between them."""
    return min(5, max(1, 1 + 4 * (one - value) / (one - five)))


def visible(key):
    """Joints you can see from outside: wall seams, the edges of separate panels and the lid seams."""
    s = concept(key)
    X, Y = s.size
    lid = len(s.lid_x) * Y + len(s.lid_y) * X
    inner = lambda q: q[4] == 0 and not (q[0] == q[1] in (0, s.X) or q[2] == q[3] in (0, s.Y))
    return round(lid + sum((q[1] - q[0]) + (q[3] - q[2]) + q[4] for q in seams(s) if not inner(q)))


def shells():
    # judged, with the bending study as the main reason; see concepts.md
    strength = {"four_equal": 4, "four_uneven": 4, "six": 3, "three_slices": 3.5, "flat_panels": 2, "frame": 2.5}
    out = {}
    for key, n in SHELLS.items():
        n["visible"] = visible(key)
        out[key] = {
            "safety": line(n["seams_mains"], 0, 800),
            "strength": strength[key],
            "reliability": line(n["screws"], 15, 100),
            "printability": (line(n["longest"], 2, 10) + line(n["prints"], 8, 28)) / 2,
            "servicing": line(n["heaviest"], 100, 500),
            "looks": line(n["visible"], 600, 5000),
            "cost": line(n["hours"], 28, 48),
            "material": line(n["grams"], 1400, 2000)}
    return out


def layouts():
    out = {}
    for key, n in LAYOUTS.items():
        free = n["largest free area mm"]
        out[key] = {
            "distance from mains": (line(min(n["live to low voltage mm"], n["live to display mm"]), 40, 8) +
                                    line(n["base seams in the mains area mm"], 0, 300)) / 2,
            "cable length": line(n["mains cables m"] + n["other cables m"], 2.5, 5),
            "connector access": (line(n["mean screw row mm"], 40, 10) + line(n["free beside the Arduino pins mm"], 20, 2)) / 2,
            "cooling": line(n["transformer to side or rear wall mm"], 10, 130),
            "servicing": line(n["cables between trays or walls"], 8, 15),
            "mounting strength": 5 - len(n["boards on a base seam"]),
            "assembly": 7 - 1.5 * len(n["trays"]) - len(n["mains wires between trays"]) / 2,
            "lid clearance": 4,
            "free space": line(free[0] * free[1] / 100, 250, 50)}
    return out


def total(scores, weights):
    """Percent of the best possible result."""
    return 100 * sum(scores[k] * w for k, w in weights.items()) / 5 / sum(weights.values())


def stable(table, weights, fails=()):
    """Order when one weight is halved or doubled, or one score of the best one drops by a full point."""
    valid = {k: v for k, v in table.items() if k not in fails}
    order = sorted(valid, key=lambda k: -total(valid[k], weights))
    best, changed = order[0], []
    for name in weights:
        for factor in (0.5, 2):
            w = {**weights, name: weights[name] * factor}
            first = max(valid, key=lambda k: total(valid[k], w))
            if first != best:
                changed.append(f"{name} × {factor:g}: {first}")
        lower = {**valid[best], name: valid[best][name] - 1}
        rest = max(total(valid[k], weights) for k in order[1:])
        if total(lower, weights) < rest:
            changed.append(f"{name} of the winner one point lower: {order[1]}")
    return order, changed


def show(title, table, weights, names, fails=()):
    order, changed = stable(table, weights, fails)
    print(f"\n{title}\n\n| | Weight | " + " | ".join(names[k] for k in table) + " |\n|---|" + "---|" * (len(table) + 1))
    for k, w in weights.items():
        print(f"| {k.capitalize()} | {w} | " + " | ".join(f"{table[c][k]:.1f}" for c in table) + " |")
    print("| **Total, %** | 100 | " + " | ".join(f"**{total(table[c], weights):.0f}**" + (" out" if c in fails else "") for c in table) + " |")
    print("out:", "; ".join(f"{names[k]}: {v}" for k, v in dict(fails).items()) or "none")
    print("order:", ", ".join(order), "\nthe winner changes if:", "; ".join(changed) or "never")
    return {"scores": {c: {**{k: round(v, 2) for k, v in s.items()}, "total": round(total(s, weights), 1)} for c, s in table.items()},
            "weights": weights, "order": order, "winner changes if": changed, "out": dict(fails) if fails else {}}


if __name__ == "__main__":
    a = show("Shells", shells(), SHELL_WEIGHTS, {k: v["title"] for k, v in SHELLS.items()}, broken_rules())
    b = show("Layouts", layouts(), LAYOUT_WEIGHTS, {k: v["title"] for k, v in LAYOUTS.items()})
    pairs = {"four_uneven": "side_by_side", "four_equal": "side_by_side", "three_slices": "long_and_narrow",
             "flat_panels": "side_by_side", "frame": "side_by_side"}
    both = {f"{s} + {l}": round((a["scores"][s]["total"] + b["scores"][l]["total"]) / 2, 1) for s, l in pairs.items()}
    print("\nshell and layout together:", both)
    print("visible joints:", {k: v["visible"] for k, v in SHELLS.items()})
    (OUT / "concept_scores.json").write_text(json.dumps({"shells": a, "layouts": b, "together": both}, indent=1, ensure_ascii=False),
                                             encoding="utf-8")
