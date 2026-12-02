#!/usr/bin/env python3
"""Draw the E1 error over the scored window for the four runs in ``results/``.

Reads ``results/*/run-a/truth-comparison.json`` and writes
``results/figures/e1-error-over-time.svg``: one line per run, horizontal error
above and vertical error below, against simulator time since that run's first
scored sample. Standard library only; the output is deterministic, so re-running
it reproduces the committed figure byte for byte.

    python scripts/plot_results.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
OUTPUT = RESULTS / "figures" / "e1-error-over-time.svg"

RUNS = (
    ("C1", "p01l-e1ab-C1-20260930T173942Z", "#0072B2"),
    ("C2", "p01l-e1ab-C2-20260930T174328Z", "#D55E00"),
    ("C3", "p01l-e1ab-C3-20260930T175425Z", "#009E73"),
    ("C4b", "p01l-e1ab-C4b-20260930T180303Z", "#CC79A7"),
)

WIDTH, HEIGHT = 900, 640
LEFT, RIGHT, TOP, BOTTOM = 78, 24, 64, 52
PANEL_HEIGHT, PANEL_GAP = 236, 58

PANELS = (
    ("horizontal error (m)", "error_horizontal_m", 0.16, (0.0, 0.05, 0.10, 0.15), 0.15, "max bound 0.15 m"),
    ("vertical error (m)", "error_vertical_m", 0.20, (0.0, 0.05, 0.10, 0.15, 0.20), 0.30, ""),
)

FONT = 'font-family="Helvetica, Arial, sans-serif"'


def fmt(value: float) -> str:
    return f"{value:.1f}"


def main() -> int:
    series = []
    span = 0.0
    for label, directory, colour in RUNS:
        truth = json.loads((RESULTS / directory / "run-a" / "truth-comparison.json").read_text(encoding="utf-8"))
        samples = truth["samples"]
        first = samples[0]["time_ns"]
        seconds = [(sample["time_ns"] - first) / 1e9 for sample in samples]
        span = max(span, seconds[-1])
        series.append((label, colour, seconds, samples))

    plot_width = WIDTH - LEFT - RIGHT
    x_max = 25.0  # the scored window is about 21 s long in every run
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">',
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#ffffff"/>',
        f'<text x="{LEFT}" y="24" {FONT} font-size="15" fill="#1B1914">'
        "E1: the published pose against the simulator's pose, over the scored window</text>",
        f'<text x="{LEFT}" y="44" {FONT} font-size="12" fill="#555555">'
        "one line per run; drawn from results/*/run-a/truth-comparison.json by scripts/plot_results.py</text>",
    ]

    legend_x = LEFT
    for label, _, colour in RUNS:
        parts.append(f'<line x1="{legend_x}" y1="56" x2="{legend_x + 22}" y2="56" stroke="{colour}" stroke-width="2.5"/>')
        parts.append(f'<text x="{legend_x + 28}" y="60" {FONT} font-size="12" fill="#1B1914">run {label}</text>')
        legend_x += 28 + 14 + 8 * len(label)

    for index, (name, key, y_max, ticks, bound, bound_label) in enumerate(PANELS):
        top = TOP + index * (PANEL_HEIGHT + PANEL_GAP)
        bottom = top + PANEL_HEIGHT

        def x(seconds: float) -> float:
            return LEFT + plot_width * seconds / x_max

        def y(value: float) -> float:
            return bottom - PANEL_HEIGHT * value / y_max

        for tick in ticks:
            parts.append(f'<line x1="{LEFT}" y1="{fmt(y(tick))}" x2="{WIDTH - RIGHT}" y2="{fmt(y(tick))}" stroke="#dddddd" stroke-width="1"/>')
            parts.append(f'<text x="{LEFT - 8}" y="{fmt(y(tick) + 4)}" {FONT} font-size="11" text-anchor="end" fill="#333333">{tick:.2f}</text>')
        for second in range(0, int(x_max) + 1, 5):
            parts.append(f'<line x1="{fmt(x(second))}" y1="{top}" x2="{fmt(x(second))}" y2="{bottom}" stroke="#eeeeee" stroke-width="1"/>')
            parts.append(f'<text x="{fmt(x(second))}" y="{bottom + 16}" {FONT} font-size="11" text-anchor="middle" fill="#333333">{second}</text>')
        parts.append(f'<rect x="{LEFT}" y="{top}" width="{plot_width}" height="{PANEL_HEIGHT}" fill="none" stroke="#999999" stroke-width="1"/>')
        if bound <= y_max:
            parts.append(f'<line x1="{LEFT}" y1="{fmt(y(bound))}" x2="{WIDTH - RIGHT}" y2="{fmt(y(bound))}" stroke="#8E3B2C" stroke-width="1.5" stroke-dasharray="6 4"/>')
            parts.append(f'<text x="{WIDTH - RIGHT - 6}" y="{fmt(y(bound) - 5)}" {FONT} font-size="11" text-anchor="end" fill="#8E3B2C">{bound_label}</text>')
        parts.append(f'<text x="{LEFT - 52}" y="{fmt(top + PANEL_HEIGHT / 2)}" {FONT} font-size="12" fill="#1B1914" transform="rotate(-90 {LEFT - 52} {fmt(top + PANEL_HEIGHT / 2)})">{name}</text>')
        for label, colour, seconds, samples in series:
            points = " ".join(f"{fmt(x(s))},{fmt(y(sample[key]))}" for s, sample in zip(seconds, samples))
            parts.append(f'<polyline fill="none" stroke="{colour}" stroke-width="1.4" stroke-linejoin="round" points="{points}"/>')

    parts.append(f'<text x="{LEFT + plot_width / 2}" y="{HEIGHT - 14}" {FONT} font-size="12" text-anchor="middle" fill="#1B1914">'
                 "simulator time since each run's first scored sample (s)</text>")
    parts.append("</svg>\n")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text("\n".join(parts), encoding="utf-8")
    print(f"wrote {OUTPUT.relative_to(ROOT)} from {len(series)} runs, {span:.1f} s of scored window")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
