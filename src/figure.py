"""Render a standalone, dependency-free SVG from summary.csv in the working directory."""

import csv
from pathlib import Path

with Path("summary.csv").open(newline="") as file:
    table = {(r["pool"], r["model"], r["year"]): r for r in csv.DictReader(file)}
ink = "#142d43"
muted = "#425c70"
teal = "#006f6b"
rust = "#b04a26"
parts = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1050" height="555" viewBox="0 0 1050 555" role="img" aria-labelledby="name desc">',
    '<title id="name">Does recovering the review list recover more hydrofracture labels?</title>',
    '<desc id="desc">Paired midpoint minus random retrieval. Overlap rises for all designs. Under observed screening with a one kilometre buffer, differences in label hits are 0.000 and 0.002.</desc>',
    '<rect width="1050" height="555" fill="#f7fafc"/>',
    '<g font-family="DejaVu Sans, Arial, sans-serif">',
]


def text(x, y, msg, size=16, color=ink, bold=False, anchor="start"):
    weight = 700 if bold else 400
    parts.append(
        f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{msg}</text>'
    )


def line(x, y, u, v, color="#c0ced8", w=1):
    parts.append(
        f'<line x1="{x}" y1="{y}" x2="{u}" y2="{v}" stroke="{color}" stroke-width="{w}"/>'
    )


text(
    28,
    39,
    "Closer list agreement can coexist with unchanged HF counts",
    26,
    ink,
    True,
)
text(
    28,
    70,
    "Midpoint minus random date, in lakes per review list. Each comparison averages 500 paired replays.",
    16,
    muted,
)
for x, title in [
    (28, "Screening"),
    (288, "Year"),
    (401, "Extra HF labels found"),
    (760, "Extra full-list matches"),
]:
    text(x, 111, title, 17, ink, True)
line(28, 125, 1020, 125)
for j, (pool, model, name) in enumerate(
    [
        ("full", "original", "Full archive"),
        ("full", "buffer1", "Full archive + 1 km"),
        ("observed", "original", "Retained dates"),
        ("observed", "buffer1", "Retained dates + 1 km"),
    ]
):
    y = 129 + j * 85
    if j == 3:
        parts.append(
            f'<rect x="15" y="{y}" width="1016" height="83" rx="5" fill="#daeee9"/>'
        )
    text(28, y + 48, name, 16, ink, j == 3)
    for col, year in enumerate(("2019", "2018")):
        row = table[pool, model, year]
        v = y + 24 + col * 34
        text(286, v + 6, year, 16, muted)
        for key, center, scale, number in [
            ("hit_delta", 502, 155, 702),
            ("list_delta", 759, 112, 1008),
        ]:
            amount = float(row[key])
            x = center + scale * amount
            clr = teal if amount > 0 else rust if amount < 0 else muted
            line(center, v - 16, center, v + 16, "#728d9b")
            line(center, v, x, v, clr, 4)
            parts.append(f'<circle cx="{x}" cy="{v}" r="5" fill="{clr}"/>')
            label = f"{amount:+.3f}" if amount else "0.000"
            text(number, v + 6, label, 16, clr, True, "end")
    if j < 3:
        line(28, y + 82, 1020, y + 82, "#dce5ec")
text(
    28,
    500,
    "HF = expert hydrofracture label. Full lists rank lakes before any simulated date removal.",
    15,
    muted,
)
text(
    28,
    526,
    "The 1 km check excludes nearby training outlines. Replays reuse the same lakes within each year.",
    15,
    muted,
)
parts.append("</g></svg>")
Path("retrieval.svg").write_text("\n".join(parts) + "\n", encoding="utf-8")
