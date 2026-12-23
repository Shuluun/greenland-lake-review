"""Draw the measurement audit from the published aggregate tables."""

import argparse
import csv
import math
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent


def render(folder, target):
    def table(name):
        with (folder / (name + ".csv")).open() as f:
            return list(csv.DictReader(f))

    r = next(
        s
        for s in table("calibration")
        if s["day"] == "pooled"
        and s["group"] == "val"
        and s["sample"] == "wet"
        and s["grid"] == "fraction"
    )
    offset = [
        s
        for s in table("offset")
        if s["support"] == "catalogue_2022" and s["day"] != "pooled"
    ]
    counts = [
        s for s in table("catalogue") if s["day"] == "pooled" and s["listed"] == "1"
    ]
    pairs = next(
        s
        for s in table("boundaries")
        if s["day"] == "pooled" and s["quantity"] == "fraction"
    )
    ink = "#122f41"
    gray = "#415d6b"
    teal = "#00756b"
    gold = "#ad5600"
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="584" viewBox="0 0 1080 584" role="img" aria-labelledby="title desc">',
        '<title id="title">Reconstructing Greenland surface water from Sentinel-2</title>',
        '<desc id="desc">Eight clear-favoured dates. Ignoring the L1C offset reduces mapped water. Some listed zero counts coincide with mapped water covering more than five percent of the lake outline.</desc>',
        '<rect width="1080" height="584" fill="#fbfcfa"/>',
        '<g font-family="DejaVu Sans, sans-serif">',
    ]

    def txt(x, y, s, size=16, col=ink, weight=400, anchor="start"):
        out.append(
            f'<text x="{x}" y="{y}" fill="{col}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(s))}</text>'
        )

    def line(x, y, x2, y2, color="#d6e3e5", w=1):
        out.append(
            f'<line x1="{x}" x2="{x2}" y1="{y}" y2="{y2}" stroke="{color}" stroke-width="{w}"/>'
        )

    def dot(x, y, col):
        out.append(
            f'<circle cx="{x}" cy="{y}" r="5.5" fill="{col}" stroke="white" stroke-width="1"/>'
        )

    txt(
        36, 37, "CENTRAL WEST GREENLAND    /    SENTINEL-2    /    22WEB", 14, teal, 700
    )
    txt(36, 78, "How much of each lake outline looks like water?", 31, ink, 700)
    txt(
        36,
        111,
        f"2019 check   •   {r['n']} wet validation records   •   Mean absolute difference from the archive {float(r['mae']) * 100:.3f} percentage points",
        17,
        gray,
    )
    line(36, 133, 1044, 133)
    txt(36, 171, "2022   /   Mean water cover by date", 21, ink, 700)
    dot(44, 205, teal)
    txt(57, 211, "Offset applied", 16, teal)
    dot(221, 205, gold)
    txt(234, 211, "Offset omitted", 16, gold)
    txt(533, 211, "Clear pairs", 14, gray, 400, "end")
    cap = math.ceil(10 * max(float(s["mean_x"]) for s in offset)) / 10

    def scale(v):
        return 125 + v / cap * 307

    for i in range(5):
        v = i / 4 * cap
        x = scale(v)
        line(x, 230, x, 467)
        txt(x, 490, f"{100 * v:g}%", 14, gray, 400, "middle")
    for i, s in enumerate(offset):
        x = scale(float(s["mean_x"]))
        x0 = scale(float(s["mean_y"]))
        y = 243 + i * 30
        txt(36, y + 5, s["day"][4:6] + " / " + s["day"][6:], 15, gray)
        line(x0, y, x, y, "#8ca7a9", 3)
        dot(x0, y, gold)
        dot(x, y, teal)
        txt(533, y + 5, s["n"], 15, gray, 400, "end")
    line(560, 155, 560, 496)
    txt(593, 171, "2022   /   Listed observations", 21, ink, 700)
    txt(593, 209, "Share exceeding 5% mapped water cover", 16, gray)
    for i, s in enumerate(counts):
        y = 251 + i * 79
        frac = int(s["above_005"]) / int(s["n"])
        txt(
            593,
            y,
            "Zero count" if s["positive"] == "0" else "Positive count",
            16,
            ink,
            700,
        )
        txt(1037, y, f"{s['above_005']} / {s['n']}   ({frac:.1%})", 16, ink, 400, "end")
        line(594, y + 23, 1036, y + 23, "#dae7e6", 14)
        line(594, y + 23, 594 + 442 * frac, y + 23, teal, 14)
    line(593, 389, 1041, 389)
    txt(593, 420, "Change of outline", 17, ink, 700)
    txt(593, 449, f"On {pairs['n']} paired dates and locations, changing the", 16, gray)
    txt(
        593,
        473,
        f"outline shifted cover by {100 * float(pairs['mae']):.2f} points on average",
        16,
        gray,
    )
    txt(593, 497, "in absolute terms.", 16, gray)
    line(36, 518, 1044, 518)
    txt(
        36,
        546,
        "The 2022 comparisons use clear observations within catalogue outlines. Both offsets use the same cloud filter.",
        15,
        gray,
    )
    txt(
        36,
        569,
        "Eight selected dates, repeated locations. The two water definitions differ. Neither establishes drainage mechanism.",
        15,
        gray,
    )
    out.append("</g></svg>")
    target.write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path, default=HERE / "results", nargs="?")
    args = p.parse_args()
    render(args.folder, args.folder / "measurement.svg")
