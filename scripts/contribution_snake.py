"""Draw the GitHub calendar once. Only the snake moves, always on empty cells."""
from datetime import date
from math import dist
from pathlib import Path

STEP = 16
LEFT, TOP = 24, 46
LEVELS = ("NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE")
PALETTES = {
    "dark": ("#212830", "#59636e", "#919ba7", "#c5cdd6", "#f0f6fc"),
    "light": ("#ebedf0", "#b6bec9", "#818b98", "#4c5663", "#1f2328"),
}


def route(weeks):
    """Loop above and below the active cells, with a spare lane on each edge."""
    count = len(weeks)
    wave = [0, 0, 1, 1, 2, 2, 2, 1, 1, 0]
    occupied = [[d["weekday"] for d in week["contributionDays"] if d["contributionCount"]]
                for week in weeks]
    upper = [min(wave[x % len(wave)], min(rows, default=7) - 1)
             for x, rows in enumerate(occupied)]
    lower = [max(6 - wave[(x + 3) % len(wave)], max(rows, default=-1) + 1)
             for x, rows in enumerate(occupied)]

    def across(track, safer):
        # Each horizontal step must be clear in BOTH columns. Vertical
        # steps stay on the same side of every contribution in that column.
        points = [(-1, track[0])]
        for x, y in enumerate(track):
            points.append((x, points[-1][1]))
            if x + 1 < count:
                next_y = safer(y, track[x + 1])
                if next_y != points[-1][1]:
                    points.append((x, next_y))
        return points + [(count, points[-1][1])]

    loop = across(upper, min) + across(lower, max)[::-1]
    return [(LEFT + x * STEP, TOP + y * STEP) for x, y in loop]


def moving_snake(weeks, color):
    points = route(weeks)
    path = "M" + " ".join(f"{x},{y}" for x, y in points) + "Z"
    length = sum(dist(p, points[i - 1]) for i, p in enumerate(points))
    speed = 92  # SVG units per second
    parts = [f'<defs><path id="route" d="{path}"/></defs>',
             '<style>@media (prefers-reduced-motion: reduce) { #snake { display:none } }</style>',
             f'<g id="snake" fill="{color}">']
    for i, size in reversed(list(enumerate([14, 12, 11, 10, 9, 8, 7, 5]))):
        offset = (STEP * 10 - 14 * i) / speed
        parts.append(f'<g><animateMotion dur="{length / speed:.4f}s" begin="-{offset:.4f}s" '
                     'rotate="auto" repeatCount="indefinite"><mpath xlink:href="#route"/></animateMotion>'
                     f'<rect x="{-size/2}" y="{-size/2}" width="{size}" height="{size}" rx="3.5"/>')
        if i == 0:
            parts.append('<path stroke="#0d1117" stroke-width="2.4" stroke-linecap="round" '
                         'd="M2 -3h.5 M2 3h.5"/>')
        parts.append('</g>')
    return "".join(parts) + "</g>"


def render(weeks, theme):
    colors = PALETTES[theme]
    text, muted, snake = (("#f0f6fc", "#aab4be", "#79c0ff") if theme == "dark"
                          else ("#1f2328", "#59636e", "#0969da"))
    width = (len(weeks) - 1) * STEP + 2 * LEFT
    cells, labels = [], []
    total = active = 0
    last_label = -100
    for col, week in enumerate(weeks):
        x = LEFT + col * STEP
        for day in week["contributionDays"]:
            y = TOP + day["weekday"] * STEP
            d = date.fromisoformat(day["date"])
            n = day["contributionCount"]
            active += n > 0
            total += n
            fill = colors[LEVELS.index(day["contributionLevel"])]
            cells.append(f'<rect x="{x-6}" y="{y-6}" width="12" height="12" rx="3" fill="{fill}">'
                         f'<title>{d}: {n}</title></rect>')
            if d.day == 1 and x - last_label >= 48 and width - x >= 28:
                labels.append(f'<text x="{x-6}" y="15">{d:%b}</text>')
                last_label = x
    legend = "".join(f'<rect x="{width - 148 + i * STEP}" y="179" width="12" '
                     f'height="12" rx="3" fill="{c}"/>' for i, c in enumerate(colors))
    summary = f'{total:,} contributions in the last year'
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
  width="{width}" height="202" viewBox="0 0 {width} 202" role="img" aria-labelledby="summary">
  <title id="summary">{summary}, {active} active days</title>
  <g font-family="Arial, Helvetica, sans-serif" font-size="15" fill="{muted}">
    {''.join(labels)}
    <text x="18" y="191" font-size="17"><tspan fill="{text}" font-weight="bold">{summary}</tspan> · {active} active days</text>
    <text x="{width - 158}" y="190" text-anchor="end">Less</text>
    {legend}
    <text x="{width - 62}" y="190">More</text>
  </g>
  <g id="calendar">{''.join(cells)}</g>
  {moving_snake(weeks, snake)}
</svg>
"""


def write_snakes(weeks, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    for theme in PALETTES:
        (directory / f"snake-{theme}.svg").write_text(render(weeks, theme), encoding="utf-8")
