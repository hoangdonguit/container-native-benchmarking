from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from .iperf import analyze_iperf_file
from .jmeter import analyze_jmeter_file
from .statistics_utils import describe, round_float


PHASE1 = (
    (
        "bare-metal",
        "Bare-metal Nginx",
        20000,
        "results/raw/results_case1c_20krps_run{run}.jtl",
    ),
    (
        "docker-host",
        "Docker host networking",
        20000,
        "results/raw/results_case2c_20krps_run{run}.jtl",
    ),
    (
        "docker-bridge",
        "Docker bridge networking",
        20000,
        "results/raw/results_case3c_20krps_run{run}.jtl",
    ),
)

PHASE2 = (
    (
        "cubic-clean",
        "CUBIC",
        "clean",
        "data/phase2-iperf/cubic-clean-run{run}.json",
    ),
    (
        "cubic-loss-1pct",
        "CUBIC",
        "1% packet loss",
        "data/phase2-iperf/cubic-loss-1pct-run{run}.json",
    ),
    (
        "bbr-clean",
        "BBR",
        "clean",
        "data/phase2-iperf/bbr-clean-run{run}.json",
    ),
    (
        "bbr-loss-1pct",
        "BBR",
        "1% packet loss",
        "data/phase2-iperf/bbr-loss-1pct-run{run}.json",
    ),
    (
        "cubic-delay50ms-loss2pct",
        "CUBIC",
        "50 ms delay + 2% packet loss",
        "data/phase2-iperf/"
        "cubic-delay50ms-loss2pct-run{run}.json",
    ),
    (
        "bbr-delay50ms-loss2pct",
        "BBR",
        "50 ms delay + 2% packet loss",
        "data/phase2-iperf/"
        "bbr-delay50ms-loss2pct-run{run}.json",
    ),
)

PHASE3 = (
    (
        "A",
        "Direct Nginx",
        "Nginx: 3.0 CPU",
        "results/raw_vfinal2/"
        "caseA_{rps}rps/run{run}.jtl",
    ),
    (
        "B",
        "HAProxy + one Nginx backend",
        "HAProxy: 1.0 CPU; Nginx: 2.0 CPU",
        "results/raw_vfinal2/"
        "caseB_{rps}rps/run{run}.jtl",
    ),
    (
        "C",
        "HAProxy + two Nginx backends",
        "HAProxy: 1.0 CPU; Nginx: 1.0 + 1.0 CPU",
        "results/raw_vfinal2/"
        "caseC_{rps}rps/run{run}.jtl",
    ),
)

PHASE4_CASES = ("11", "12")
PHASE4_VUS = (50, 100, 200, 500)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Generate canonical processed benchmark results."
        )
    )

    parser.add_argument(
        "--repo-root",
        default=".",
        help="Repository root.",
    )

    parser.add_argument(
        "--raw-data-root",
        default=None,
        help=(
            "Root containing the external results/raw, "
            "results/raw_vfinal2, and "
            "results/archive_jmeter_limit directories. "
            "Defaults to the repository root."
        ),
    )

    parser.add_argument(
        "--output-dir",
        default="results/processed",
        help="Output directory relative to the repository root.",
    )

    parser.add_argument(
        "--warmup-seconds",
        type=int,
        default=35,
        help="Warm-up window excluded from JMeter analysis.",
    )

    return parser.parse_args()


def write_csv(
    path: Path,
    rows: list[dict[str, Any]],
) -> None:
    if not rows:
        raise ValueError(
            f"refusing to write an empty CSV: {path}"
        )

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file_obj:
        writer = csv.DictWriter(
            file_obj,
            fieldnames=list(rows[0].keys()),
            lineterminator="\n",
        )

        writer.writeheader()
        writer.writerows(rows)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as file_obj:
        while chunk := file_obj.read(1024 * 1024):
            digest.update(chunk)

    return digest.hexdigest()


def require_file(
    repo_root: Path,
    relative_path: str,
) -> Path:
    path = repo_root / relative_path

    if not path.is_file():
        raise FileNotFoundError(
            f"required input file is missing: {relative_path}"
        )

    return path


def aggregate_rows(
    rows: list[dict[str, Any]],
    *,
    group_fields: tuple[str, ...],
    metric_fields: tuple[str, ...],
) -> list[dict[str, Any]]:
    groups: dict[
        tuple[object, ...],
        list[dict[str, Any]],
    ] = defaultdict(list)

    for row in rows:
        group_key = tuple(
            row[field]
            for field in group_fields
        )

        groups[group_key].append(row)

    output: list[dict[str, Any]] = []

    for group_key in sorted(
        groups,
        key=lambda value: tuple(map(str, value)),
    ):
        items = groups[group_key]

        summary: dict[str, Any] = {
            field: value
            for field, value in zip(
                group_fields,
                group_key,
                strict=True,
            )
        }

        summary["runs"] = len(items)

        if "analyzed_rows" in items[0]:
            summary["samples_total"] = sum(
                int(item["analyzed_rows"])
                for item in items
            )

        for metric in metric_fields:
            values = [
                float(item[metric])
                for item in items
                if item.get(metric) not in (None, "")
            ]

            if not values:
                continue

            metric_statistics = describe(values)

            for statistic_name, value in metric_statistics.items():
                summary[
                    f"{metric}_{statistic_name}"
                ] = round_float(value)

        output.append(summary)

    return output


def generate_phase1(
    repo_root: Path,
    warmup_seconds: int,
) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
    rows: list[dict[str, Any]] = []

    for (
        mode_id,
        mode,
        configured_rps,
        template,
    ) in PHASE1:
        for run in range(1, 4):
            relative_path = template.format(
                run=run
            )

            result = analyze_jmeter_file(
                require_file(
                    repo_root,
                    relative_path,
                ),
                display_path=relative_path,
                warmup_seconds=warmup_seconds,
            ).to_dict()

            rows.append(
                {
                    "mode_id": mode_id,
                    "mode": mode,
                    "configured_rps": configured_rps,
                    "run": run,
                    **result,
                }
            )

    summary = aggregate_rows(
        rows,
        group_fields=(
            "mode_id",
            "mode",
            "configured_rps",
        ),
        metric_fields=(
            "achieved_rps",
            "mean_ms",
            "p95_ms",
            "p99_ms",
            "p999_ms",
            "error_rate_percent",
        ),
    )

    return rows, summary


def generate_phase2(
    repo_root: Path,
) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
    rows: list[dict[str, Any]] = []

    for (
        scenario,
        algorithm,
        condition,
        template,
    ) in PHASE2:
        for run in range(1, 4):
            relative_path = template.format(
                run=run
            )

            result = analyze_iperf_file(
                require_file(
                    repo_root,
                    relative_path,
                ),
                display_path=relative_path,
            ).to_dict()

            rows.append(
                {
                    "scenario": scenario,
                    "algorithm": algorithm,
                    "condition": condition,
                    "run": run,
                    **result,
                }
            )

    summary = aggregate_rows(
        rows,
        group_fields=(
            "scenario",
            "algorithm",
            "condition",
        ),
        metric_fields=(
            "receiver_mbps",
            "sender_mbps",
            "retransmits",
            "mean_rtt_ms",
        ),
    )

    for row in summary:
        receiver_mean = float(
            row["receiver_mbps_mean"]
        )

        receiver_stdev = float(
            row["receiver_mbps_stdev"]
        )

        row["receiver_cv_percent"] = round_float(
            (
                100.0
                * receiver_stdev
                / receiver_mean
            )
            if receiver_mean
            else 0.0
        )

    return rows, summary


def generate_phase3(
    repo_root: Path,
    warmup_seconds: int,
) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
    rows: list[dict[str, Any]] = []

    for (
        architecture_id,
        architecture,
        cpu_allocation,
        template,
    ) in PHASE3:
        for configured_rps in (300, 480, 840):
            for run in range(1, 6):
                relative_path = template.format(
                    rps=configured_rps,
                    run=run,
                )

                result = analyze_jmeter_file(
                    require_file(
                        repo_root,
                        relative_path,
                    ),
                    display_path=relative_path,
                    warmup_seconds=warmup_seconds,
                ).to_dict()

                rows.append(
                    {
                        "architecture_id": (
                            architecture_id
                        ),
                        "architecture": architecture,
                        "cpu_allocation": (
                            cpu_allocation
                        ),
                        "total_cpu": 3.0,
                        "configured_rps": (
                            configured_rps
                        ),
                        "run": run,
                        **result,
                    }
                )

    summary = aggregate_rows(
        rows,
        group_fields=(
            "architecture_id",
            "architecture",
            "cpu_allocation",
            "total_cpu",
            "configured_rps",
        ),
        metric_fields=(
            "achieved_rps",
            "mean_ms",
            "p95_ms",
            "p99_ms",
            "p999_ms",
            "error_rate_percent",
        ),
    )

    return rows, summary


def generate_benchmark_validity(
    repo_root: Path,
    warmup_seconds: int,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    configured_limit_rps = 5000

    for case_id in PHASE4_CASES:
        for virtual_users in PHASE4_VUS:
            relative_path = (
                "results/archive_jmeter_limit/"
                f"results_case{case_id}_"
                f"vu{virtual_users}.jtl"
            )

            result = analyze_jmeter_file(
                require_file(
                    repo_root,
                    relative_path,
                ),
                display_path=relative_path,
                warmup_seconds=warmup_seconds,
            ).to_dict()

            achieved_rps = float(
                result["achieved_rps"]
            )

            rows.append(
                {
                    "legacy_case_id": case_id,
                    "virtual_users": (
                        virtual_users
                    ),
                    "configured_limit_rps": (
                        configured_limit_rps
                    ),
                    "limit_utilization_percent": (
                        round_float(
                            100.0
                            * achieved_rps
                            / configured_limit_rps
                        )
                    ),
                    "classification": (
                        "invalidated-"
                        "load-generator-ceiling"
                    ),
                    **result,
                }
            )

    return rows


def main() -> int:
    args = parse_args()

    repo_root = Path(
        args.repo_root
    ).resolve()

    raw_data_root = (
        Path(args.raw_data_root).resolve()
        if args.raw_data_root
        else repo_root
    )

    output_dir = (
        repo_root / args.output_dir
    ).resolve()

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    phase1_rows, phase1_summary = (
        generate_phase1(
            raw_data_root,
            args.warmup_seconds,
        )
    )

    phase2_rows, phase2_summary = (
        generate_phase2(repo_root)
    )

    phase3_rows, phase3_summary = (
        generate_phase3(
            raw_data_root,
            args.warmup_seconds,
        )
    )

    validity_rows = (
        generate_benchmark_validity(
            raw_data_root,
            args.warmup_seconds,
        )
    )

    outputs = {
        "phase1-per-run.csv": phase1_rows,
        "phase1-summary.csv": phase1_summary,
        "phase2-per-run.csv": phase2_rows,
        "phase2-summary.csv": phase2_summary,
        "phase3-per-run.csv": phase3_rows,
        "phase3-summary.csv": phase3_summary,
        (
            "benchmark-validity-"
            "jmeter-ceiling.csv"
        ): validity_rows,
    }

    for filename, rows in outputs.items():
        write_csv(
            output_dir / filename,
            rows,
        )

    canonical_manifest = require_file(
        repo_root,
        (
            "data/manifests/"
            "canonical-raw-artifacts.sha256"
        ),
    )

    phase2_manifest = require_file(
        repo_root,
        (
            "data/manifests/"
            "phase2-public-json.sha256"
        ),
    )

    generation_manifest = {
        "schema_version": 1,
        "analysis_policy": {
            "jmeter_warmup_seconds": (
                args.warmup_seconds
            ),
            "throughput_window": (
                "first analyzed request start "
                "to last analyzed request completion"
            ),
            "percentile_method": (
                "linear interpolation"
            ),
            "aggregation": (
                "per-run metrics aggregated "
                "across repeated runs"
            ),
            "sample_standard_deviation": True,
        },
        "dataset_counts": {
            "phase1_runs": len(phase1_rows),
            "phase2_runs": len(phase2_rows),
            "phase3_runs": len(phase3_rows),
            "benchmark_validity_runs": (
                len(validity_rows)
            ),
        },
        "input_manifests": {
            "canonical_raw_artifacts": {
                "path": (
                    canonical_manifest
                    .relative_to(repo_root)
                    .as_posix()
                ),
                "sha256": sha256_file(
                    canonical_manifest
                ),
            },
            "phase2_public_json": {
                "path": (
                    phase2_manifest
                    .relative_to(repo_root)
                    .as_posix()
                ),
                "sha256": sha256_file(
                    phase2_manifest
                ),
            },
        },
        "outputs": sorted(outputs),
    }

    (
        output_dir
        / "generation-manifest.json"
    ).write_text(
        json.dumps(
            generation_manifest,
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    print(
        "Generated canonical results in: "
        f"{output_dir}"
    )

    for filename in sorted(outputs):
        print(
            f"  - {filename}: "
            f"{len(outputs[filename])} rows"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
