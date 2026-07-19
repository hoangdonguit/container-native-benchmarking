from __future__ import annotations

import csv
import html
import math
from pathlib import Path
from typing import Iterable


RESULTS_DIR = Path("results/processed")
FIGURES_DIR = Path("results/figures")

WIDTH = 960
HEIGHT = 540
LEFT = 100
RIGHT = 45
TOP = 75
BOTTOM = 90

PLOT_WIDTH = WIDTH - LEFT - RIGHT
PLOT_HEIGHT = HEIGHT - TOP - BOTTOM

COLORS = (
    "#2563eb",
    "#dc2626",
    "#059669",
    "#7c3aed",
    "#ea580c",
)


def read_csv(name: str) -> list[dict[str, str]]:
    path = RESULTS_DIR / name

    with path.open(
        "r",
        encoding="utf-8",
        newline="",
    ) as file_obj:
        return list(csv.DictReader(file_obj))


def escape(value: object) -> str:
    return html.escape(str(value))


def text(
    x: float,
    y: float,
    value: object,
    *,
    size: int = 14,
    anchor: str = "start",
    weight: int = 400,
    fill: str = "#111827",
) -> str:
    return (
        f'<text x="{x:.2f}" y="{y:.2f}" '
        f'font-family="Arial, Helvetica, sans-serif" '
        f'font-size="{size}" '
        f'font-weight="{weight}" '
        f'text-anchor="{anchor}" '
        f'fill="{fill}">{escape(value)}</text>'
    )


def base_svg(title: str, subtitle: str) -> list[str]:
    return [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'width="{WIDTH}" height="{HEIGHT}" '
            f'viewBox="0 0 {WIDTH} {HEIGHT}">'
        ),
        (
            f'<rect width="{WIDTH}" height="{HEIGHT}" '
            'fill="#ffffff"/>'
        ),
        text(
            WIDTH / 2,
            31,
            title,
            size=22,
            anchor="middle",
            weight=700,
        ),
        text(
            WIDTH / 2,
            55,
            subtitle,
            size=13,
            anchor="middle",
            fill="#4b5563",
        ),
    ]


def finish_svg(parts: list[str], path: Path) -> None:
    parts.append("</svg>")

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(
        "\n".join(parts) + "\n",
        encoding="utf-8",
    )


def nice_max(value: float) -> float:
    if value <= 0:
        return 1.0

    magnitude = 10 ** math.floor(
        math.log10(value)
    )

    normalized = value / magnitude

    for candidate in (1, 2, 2.5, 5, 10):
        if normalized <= candidate:
            return candidate * magnitude

    return 10 * magnitude



def format_axis_tick(
    value: float,
    step: float,
) -> str:
    """Format axis ticks without collapsing distinct values."""
    if step < 0.1:
        return f"{value:.2f}"

    if step < 1:
        return f"{value:.1f}"

    if abs(value) >= 1000:
        return f"{value:,.0f}"

    return f"{value:.0f}"

def add_y_axis(
    parts: list[str],
    *,
    y_max: float,
    label: str,
    ticks: int = 5,
) -> None:
    tick_step = y_max / ticks

    for index in range(ticks + 1):
        value = tick_step * index
        y = TOP + PLOT_HEIGHT * (
            1 - index / ticks
        )

        parts.append(
            (
                f'<line x1="{LEFT}" y1="{y:.2f}" '
                f'x2="{WIDTH - RIGHT}" y2="{y:.2f}" '
                'stroke="#e5e7eb" stroke-width="1"/>'
            )
        )

        parts.append(
            text(
                LEFT - 12,
                y + 5,
                format_axis_tick(
                    value,
                    tick_step,
                ),
                size=12,
                anchor="end",
                fill="#4b5563",
            )
        )

    parts.append(
        (
            f'<line x1="{LEFT}" y1="{TOP}" '
            f'x2="{LEFT}" y2="{TOP + PLOT_HEIGHT}" '
            'stroke="#111827" stroke-width="1.5"/>'
        )
    )

    parts.append(
        (
            f'<text x="25" y="{TOP + PLOT_HEIGHT / 2:.2f}" '
            'font-family="Arial, Helvetica, sans-serif" '
            'font-size="13" text-anchor="middle" '
            'fill="#374151" '
            f'transform="rotate(-90 25 {TOP + PLOT_HEIGHT / 2:.2f})">'
            f'{escape(label)}</text>'
        )
    )


def bar_chart(
    *,
    title: str,
    subtitle: str,
    labels: list[str],
    values: list[float],
    annotations: list[str],
    y_label: str,
    output: Path,
) -> None:
    parts = base_svg(title, subtitle)

    y_max = nice_max(max(values) * 1.15)
    add_y_axis(
        parts,
        y_max=y_max,
        label=y_label,
    )

    group_width = PLOT_WIDTH / len(values)
    bar_width = min(150, group_width * 0.56)

    for index, (
        label,
        value,
        annotation,
    ) in enumerate(
        zip(
            labels,
            values,
            annotations,
            strict=True,
        )
    ):
        center_x = LEFT + group_width * (
            index + 0.5
        )

        height = PLOT_HEIGHT * value / y_max
        y = TOP + PLOT_HEIGHT - height

        parts.append(
            (
                f'<rect x="{center_x - bar_width / 2:.2f}" '
                f'y="{y:.2f}" '
                f'width="{bar_width:.2f}" '
                f'height="{height:.2f}" '
                f'rx="5" fill="{COLORS[index % len(COLORS)]}"/>'
            )
        )

        parts.append(
            text(
                center_x,
                y - 10,
                annotation,
                size=14,
                anchor="middle",
                weight=700,
            )
        )

        parts.append(
            text(
                center_x,
                TOP + PLOT_HEIGHT + 28,
                label,
                size=13,
                anchor="middle",
                weight=600,
            )
        )

    finish_svg(parts, output)


def line_chart(
    *,
    title: str,
    subtitle: str,
    x_values: list[float],
    x_labels: list[str],
    series: list[
        tuple[
            str,
            list[float],
            str,
        ]
    ],
    y_label: str,
    output: Path,
    reference_line: (
        tuple[float, str] | None
    ) = None,
) -> None:
    parts = base_svg(title, subtitle)

    all_values = [
        value
        for _, values, _ in series
        for value in values
    ]

    if reference_line is not None:
        all_values.append(reference_line[0])

    y_max = nice_max(max(all_values) * 1.12)

    add_y_axis(
        parts,
        y_max=y_max,
        label=y_label,
    )

    x_min = min(x_values)
    x_max = max(x_values)

    def x_position(value: float) -> float:
        if x_max == x_min:
            return LEFT + PLOT_WIDTH / 2

        return LEFT + PLOT_WIDTH * (
            value - x_min
        ) / (
            x_max - x_min
        )

    def y_position(value: float) -> float:
        return TOP + PLOT_HEIGHT * (
            1 - value / y_max
        )

    parts.append(
        (
            f'<line x1="{LEFT}" '
            f'y1="{TOP + PLOT_HEIGHT}" '
            f'x2="{WIDTH - RIGHT}" '
            f'y2="{TOP + PLOT_HEIGHT}" '
            'stroke="#111827" stroke-width="1.5"/>'
        )
    )

    for x_value, label in zip(
        x_values,
        x_labels,
        strict=True,
    ):
        x = x_position(x_value)

        parts.append(
            (
                f'<line x1="{x:.2f}" '
                f'y1="{TOP + PLOT_HEIGHT}" '
                f'x2="{x:.2f}" '
                f'y2="{TOP + PLOT_HEIGHT + 6}" '
                'stroke="#111827"/>'
            )
        )

        parts.append(
            text(
                x,
                TOP + PLOT_HEIGHT + 27,
                label,
                size=12,
                anchor="middle",
            )
        )

    if reference_line is not None:
        reference_value, reference_label = (
            reference_line
        )

        y = y_position(reference_value)

        parts.append(
            (
                f'<line x1="{LEFT}" y1="{y:.2f}" '
                f'x2="{WIDTH - RIGHT}" y2="{y:.2f}" '
                'stroke="#6b7280" stroke-width="2" '
                'stroke-dasharray="8 6"/>'
            )
        )

        parts.append(
            text(
                WIDTH - RIGHT - 4,
                y - 8,
                reference_label,
                size=12,
                anchor="end",
                fill="#4b5563",
            )
        )

    legend_x = LEFT
    legend_y = HEIGHT - 25

    for index, (
        name,
        values,
        color,
    ) in enumerate(series):
        points = [
            (
                x_position(x_value),
                y_position(value),
            )
            for x_value, value in zip(
                x_values,
                values,
                strict=True,
            )
        ]

        point_string = " ".join(
            f"{x:.2f},{y:.2f}"
            for x, y in points
        )

        parts.append(
            (
                f'<polyline points="{point_string}" '
                'fill="none" '
                f'stroke="{color}" stroke-width="3"/>'
            )
        )

        for x, y in points:
            parts.append(
                (
                    f'<circle cx="{x:.2f}" cy="{y:.2f}" '
                    'r="5" fill="#ffffff" '
                    f'stroke="{color}" stroke-width="3"/>'
                )
            )

        item_x = legend_x + index * 260

        parts.append(
            (
                f'<line x1="{item_x}" y1="{legend_y}" '
                f'x2="{item_x + 28}" y2="{legend_y}" '
                f'stroke="{color}" stroke-width="4"/>'
            )
        )

        parts.append(
            text(
                item_x + 38,
                legend_y + 5,
                name,
                size=12,
                weight=600,
            )
        )

    finish_svg(parts, output)


def main() -> int:
    FIGURES_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    phase1 = read_csv(
        "phase1-summary.csv"
    )

    phase1_order = {
        "bare-metal": 0,
        "docker-host": 1,
        "docker-bridge": 2,
    }

    phase1.sort(
        key=lambda row: phase1_order[
            row["mode_id"]
        ]
    )

    bar_chart(
        title="Experiment 1 — Mean Latency by Network Mode",
        subtitle=(
            "Three runs per mode; 35-second warm-up excluded"
        ),
        labels=[
            row["mode"]
            for row in phase1
        ],
        values=[
            float(row["mean_ms_mean"])
            for row in phase1
        ],
        annotations=[
            f"{float(row['mean_ms_mean']):.4f} ms"
            for row in phase1
        ],
        y_label="Mean latency (ms)",
        output=(
            FIGURES_DIR
            / "phase1-network-mode-mean-latency.svg"
        ),
    )

    phase2 = {
        row["scenario"]: row
        for row in read_csv(
            "phase2-summary.csv"
        )
    }

    degraded_names = [
        "cubic-delay50ms-loss2pct",
        "bbr-delay50ms-loss2pct",
    ]

    bar_chart(
        title="Experiment 2 — Throughput Under 50 ms Delay and 2% Loss",
        subtitle=(
            "Receiver throughput aggregated across three runs"
        ),
        labels=[
            phase2[name]["algorithm"]
            for name in degraded_names
        ],
        values=[
            float(
                phase2[name][
                    "receiver_mbps_mean"
                ]
            )
            for name in degraded_names
        ],
        annotations=[
            (
                f"{float(phase2[name]['receiver_mbps_mean']):.2f} Mbps"
            )
            for name in degraded_names
        ],
        y_label="Receiver throughput (Mbps)",
        output=(
            FIGURES_DIR
            / "phase2-degraded-throughput.svg"
        ),
    )

    phase3_rows = read_csv(
        "phase3-summary.csv"
    )

    phase3_by_architecture: dict[
        str,
        dict[int, dict[str, str]],
    ] = {}

    architecture_names: dict[str, str] = {}

    for row in phase3_rows:
        architecture_id = row[
            "architecture_id"
        ]

        architecture_names[
            architecture_id
        ] = row["architecture"]

        phase3_by_architecture.setdefault(
            architecture_id,
            {},
        )[int(row["configured_rps"])] = row

    phase3_loads = [300, 480, 840]

    line_chart(
        title="Experiment 3 — P99 Latency Under an Equal CPU Quota",
        subtitle=(
            "Median P99 across five runs; no HTTP errors"
        ),
        x_values=[
            float(value)
            for value in phase3_loads
        ],
        x_labels=[
            f"{value} RPS"
            for value in phase3_loads
        ],
        series=[
            (
                f"Case {architecture_id}: "
                f"{architecture_names[architecture_id]}",
                [
                    float(
                        phase3_by_architecture[
                            architecture_id
                        ][load][
                            "p99_ms_median"
                        ]
                    )
                    for load in phase3_loads
                ],
                COLORS[index],
            )
            for index, architecture_id in enumerate(
                ("A", "B", "C")
            )
        ],
        y_label="P99 latency (ms)",
        output=(
            FIGURES_DIR
            / "phase3-fixed-budget-p99.svg"
        ),
    )

    validity = read_csv(
        "benchmark-validity-jmeter-ceiling.csv"
    )

    validity_by_case: dict[
        str,
        dict[int, float],
    ] = {}

    for row in validity:
        validity_by_case.setdefault(
            row["legacy_case_id"],
            {},
        )[int(row["virtual_users"])] = float(
            row["achieved_rps"]
        )

    virtual_users = [50, 100, 200, 500]

    line_chart(
        title="Benchmark Validity — JMeter Throughput Ceiling",
        subtitle=(
            "Increasing virtual users approached the configured 5,000 RPS cap"
        ),
        x_values=[
            float(value)
            for value in virtual_users
        ],
        x_labels=[
            f"{value} VU"
            for value in virtual_users
        ],
        series=[
            (
                "Legacy case 11",
                [
                    validity_by_case["11"][vu]
                    for vu in virtual_users
                ],
                COLORS[0],
            ),
            (
                "Legacy case 12",
                [
                    validity_by_case["12"][vu]
                    for vu in virtual_users
                ],
                COLORS[1],
            ),
        ],
        y_label="Achieved throughput (RPS)",
        reference_line=(
            5000.0,
            "Configured ceiling: 5,000 RPS",
        ),
        output=(
            FIGURES_DIR
            / "benchmark-validity-jmeter-ceiling.svg"
        ),
    )

    for path in sorted(
        FIGURES_DIR.glob("*.svg")
    ):
        print(
            f"Generated {path} "
            f"({path.stat().st_size} bytes)"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
