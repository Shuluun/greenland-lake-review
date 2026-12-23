"""Generate the interval plot with only the Python standard library."""

import csv
import sys
from html import escape
from pathlib import Path

folder = (
    Path(sys.argv[1])
    if len(sys.argv) > 1
    else Path(__file__).resolve().parent / "results"
)
values = {}
for file in ["intervals.csv", "bridge_intervals.csv"]:
    with (folder / file).open() as f:
        for r in csv.DictReader(f):
            if r["clustering"] == "basin":
                values[(r["mask"], r["model"], r["year"], r["measure"])] = [
                    float(r[k]) for k in ("effect", "p025", "p975")
                ]
ink = "#162e43"
gray = "#455d70"
blue = "#135799"
green = "#007669"
out = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="742" viewBox="0 0 1160 742" role="img" aria-labelledby="title desc">',
    '<title id="title">Additional matches and missed hydrofracture labels per 100 reviews</title>',
    '<desc id="desc">Under the original thinning masks both seasons show extra matches, but interval estimates of extra hydrofracture hits span zero. Patterns vary with the removal mechanism and ranker.</desc>',
    '<rect width="1160" height="742" fill="#ffffff"/>',
    '<g font-family="DejaVu Sans,Arial,sans-serif">',
]


def text(x, y, s, sz=15, color=ink, bold=False, at="start"):
    out.append(
        f'<text x="{x}" y="{y}" font-size="{sz}" fill="{color}" font-weight="{700 if bold else 400}" text-anchor="{at}">{escape(s)}</text>'
    )


def line(x, y, u, v, c, w=1):
    out.append(
        f'<line x1="{x}" y1="{y}" x2="{u}" y2="{v}" stroke="{c}" stroke-width="{w}"/>'
    )


def band(y, h, c):
    out.append(f'<rect x="20" y="{y}" width="1120" height="{h}" fill="{c}"/>')


text(28, 37, "GREENLAND    /    ARCHIVE REVIEW", 14, green, True)
text(28, 76, "Does a closer match bring back more missed labels?", 30, ink, True)
text(
    28,
    108,
    "Midpoint minus random date per 100 reviews. Dots show means. Lines show the middle 95% of basin resamples.",
    16,
    gray,
)
band(127, 60, "#eaf2f7")
for x, t in [(30, "Dates removed"), (216, "Ranker"), (309, "Year")]:
    text(x, 162, t, 16, ink, True)
panels = [
    (530, "overlap", "Matches to the full list", blue),
    (910, "hf", "Missed HF labels found", green),
]
for x, metric, name, c in panels:
    text(x + 42, 151, name, 17, c, True, "middle")
    for v in (-4, -2, 0, 2, 4, 6):
        text(x + v * 28, 177, str(v), 13, gray, False, "middle")
for i in range(5):
    if i % 2 == 0:
        band(188 + 84 * i, 84, "#f4f8fb")
    line(20, 188 + 84 * i, 1140, 188 + 84 * i, "#dce7ef")
for x, _, _, _ in panels:
    for v in (-4, -2, 0, 2, 4, 6):
        line(
            x + v * 28,
            188,
            x + v * 28,
            608,
            "#587083" if v == 0 else "#deeaef",
            1.4 if v == 0 else 1,
        )
for i, (mask, model, label) in enumerate(
    [
        ("archive82", "LR", "71 scattered days"),
        ("block21", "LR", "21-day gap"),
        ("block21", "CNN", "21-day gap"),
        ("cloud_transfer", "LR", "Cloud dates"),
        ("cloud_transfer", "CNN", "Cloud dates"),
    ]
):
    y = 188 + 84 * i
    text(30, y + 48, label, 16, ink, True)
    text(218, y + 48, model, 15)
    for j, season in enumerate(["2019", "2018"]):
        row = y + 23 + 38 * j
        text(310, row + 5, season)
        for x, metric, name, c in panels:
            point, low, high = values[mask, model, season, metric]
            assert -4 < low <= high < 6
            line(x + 28 * low, row, x + 28 * high, row, c, 3)
            for bound in (low, high):
                line(x + 28 * bound, row - 4, x + 28 * bound, row + 4, c, 2)
            out.append(
                f'<circle cx="{x + 28 * point}" cy="{row}" r="5.6" stroke="white" stroke-width="1.2" fill="{c}"/>'
            )
            text(
                x + 214,
                row + 5,
                f"{point:+.2f}" if point else "0.00",
                15,
                c,
                True,
                "end",
            )
line(20, 608, 1140, 608, "#bcd1df")
text(
    28,
    643,
    "HF denotes the expert hydrofracture label. LR ranks using seasonal features. CNN ranks the daily time series.",
    15,
    gray,
)
text(
    28,
    670,
    "Each year uses 500 resamples of mapped basins, with ranks and budgets recomputed. Models stay fixed.",
    15,
    gray,
)
text(
    28,
    697,
    "Cloud dates come from three real source lakes and are applied to other archived observations as a simulation.",
    15,
    gray,
)
text(
    28,
    724,
    "Full results include 21 scattered days, equal-day controls and 100 m resampling. The 2022 proxy is separate.",
    15,
    gray,
)
out.append("</g></svg>")
(folder / "basins.svg").write_text("\n".join(out) + "\n", encoding="utf-8")
