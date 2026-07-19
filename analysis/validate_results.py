from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Validate canonical processed benchmark outputs."
        )
    )

    parser.add_argument(
        "--repo-root",
        default=".",
    )

    parser.add_argument(
        "--results-dir",
        default="results/processed",
    )

    return parser.parse_args()


def read_csv(
    path: Path,
) -> list[dict[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(
            f"missing processed result: {path}"
        )

    with path.open(
        "r",
        encoding="utf-8",
        newline="",
    ) as file_obj:
        return list(csv.DictReader(file_obj))


def as_float(
    row: dict[str, str],
    key: str,
) -> float:
    return float(row[key])


def assert_true(
    condition: bool,
    message: str,
) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    args = parse_args()

    repo_root = Path(
        args.repo_root
    ).resolve()

    results_dir = (
        repo_root / args.results_dir
    ).resolve()

    phase1 = read_csv(
        results_dir / "phase1-per-run.csv"
    )

    phase2 = read_csv(
        results_dir / "phase2-per-run.csv"
    )

    phase3 = read_csv(
        results_dir / "phase3-per-run.csv"
    )

    validity = read_csv(
        results_dir
        / "benchmark-validity-jmeter-ceiling.csv"
    )

    assert_true(
        len(phase1) == 9,
        (
            "expected 9 Phase 1 rows, "
            f"got {len(phase1)}"
        ),
    )

    assert_true(
        len(phase2) == 18,
        (
            "expected 18 Phase 2 rows, "
            f"got {len(phase2)}"
        ),
    )

    assert_true(
        len(phase3) == 45,
        (
            "expected 45 Phase 3 rows, "
            f"got {len(phase3)}"
        ),
    )

    assert_true(
        len(validity) == 8,
        (
            "expected 8 validity rows, "
            f"got {len(validity)}"
        ),
    )

    for row in phase1:
        achieved = as_float(
            row,
            "achieved_rps",
        )

        assert_true(
            abs(achieved - 20000.0) <= 50.0,
            (
                "Phase 1 throughput outside "
                f"tolerance: {row['path']}"
            ),
        )

        assert_true(
            as_float(
                row,
                "error_rate_percent",
            )
            == 0.0,
            (
                "Phase 1 errors detected: "
                f"{row['path']}"
            ),
        )

    phase2_by_scenario: dict[
        str,
        list[dict[str, str]],
    ] = defaultdict(list)

    for row in phase2:
        phase2_by_scenario[
            row["scenario"]
        ].append(row)

    for scenario, rows in (
        phase2_by_scenario.items()
    ):
        assert_true(
            len(rows) == 3,
            (
                f"Phase 2 scenario {scenario} "
                "does not contain three runs"
            ),
        )

    cubic_degraded = [
        as_float(row, "receiver_mbps")
        for row in phase2_by_scenario[
            "cubic-delay50ms-loss2pct"
        ]
    ]

    bbr_degraded = [
        as_float(row, "receiver_mbps")
        for row in phase2_by_scenario[
            "bbr-delay50ms-loss2pct"
        ]
    ]

    assert_true(
        max(cubic_degraded)
        < min(bbr_degraded),
        (
            "BBR degraded-network throughput "
            "does not exceed CUBIC in every run"
        ),
    )

    phase3_groups: dict[
        tuple[str, str],
        list[dict[str, str]],
    ] = defaultdict(list)

    for row in phase3:
        group = (
            row["architecture_id"],
            row["configured_rps"],
        )

        phase3_groups[group].append(row)

        assert_true(
            as_float(
                row,
                "error_rate_percent",
            )
            == 0.0,
            (
                "Phase 3 errors detected: "
                f"{row['path']}"
            ),
        )

        configured = as_float(
            row,
            "configured_rps",
        )

        achieved = as_float(
            row,
            "achieved_rps",
        )

        assert_true(
            (
                abs(achieved - configured)
                / configured
            )
            <= 0.02,
            (
                "Phase 3 throughput outside "
                f"2% tolerance: {row['path']}"
            ),
        )

    for group, rows in phase3_groups.items():
        assert_true(
            len(rows) == 5,
            (
                f"Phase 3 group {group} "
                "does not contain five runs"
            ),
        )

    for row in validity:
        achieved = as_float(
            row,
            "achieved_rps",
        )

        assert_true(
            achieved <= 5100.0,
            (
                "invalidated campaign exceeds "
                f"5.1K RPS: {row['path']}"
            ),
        )

        assert_true(
            row["classification"]
            == (
                "invalidated-"
                "load-generator-ceiling"
            ),
            (
                "unexpected validity "
                f"classification: {row['path']}"
            ),
        )

    print(
        "Canonical result validation: PASS"
    )

    print(f"  Phase 1 rows: {len(phase1)}")
    print(f"  Phase 2 rows: {len(phase2)}")
    print(f"  Phase 3 rows: {len(phase3)}")
    print(f"  Validity rows: {len(validity)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
