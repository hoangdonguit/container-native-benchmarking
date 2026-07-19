from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
from pathlib import Path

from .statistics_utils import percentile, round_float


@dataclass(frozen=True)
class JMeterResult:
    path: str
    warmup_seconds: int
    total_rows: int
    analyzed_rows: int
    malformed_rows: int
    duration_seconds: float
    achieved_rps: float
    mean_ms: float
    p50_ms: float
    p95_ms: float
    p99_ms: float
    p999_ms: float
    max_ms: int
    error_count: int
    error_rate_percent: float

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _is_success(
    row: dict[str, str],
    columns: dict[str, str],
) -> bool:
    success_column = columns.get("success")

    if success_column:
        return row.get(success_column, "").strip().lower() in {
            "true",
            "1",
            "yes",
            "y",
        }

    response_column = columns.get("responsecode")

    if response_column:
        value = row.get(response_column, "").strip()
        return value.isdigit() and 200 <= int(value) < 400

    return True


def analyze_jmeter_file(
    path: Path,
    *,
    display_path: str,
    warmup_seconds: int,
) -> JMeterResult:
    """Stream one JMeter CSV/JTL file and calculate per-run metrics."""
    elapsed_values: list[int] = []

    total_rows = 0
    malformed_rows = 0
    error_count = 0
    elapsed_sum = 0

    first_timestamp: int | None = None
    analyzed_start: int | None = None
    analyzed_completion_end: int | None = None

    with path.open(
        "r",
        encoding="utf-8-sig",
        errors="replace",
        newline="",
    ) as file_obj:
        reader = csv.DictReader(file_obj)

        if not reader.fieldnames:
            raise ValueError(f"{path}: missing CSV header")

        columns = {
            field.strip().lower(): field
            for field in reader.fieldnames
            if field is not None
        }

        timestamp_column = columns.get("timestamp")
        elapsed_column = columns.get("elapsed")

        if not timestamp_column or not elapsed_column:
            raise ValueError(
                f"{path}: required columns timeStamp and elapsed are missing"
            )

        for row in reader:
            total_rows += 1

            try:
                timestamp = int(float(row[timestamp_column]))
                elapsed = max(0, int(float(row[elapsed_column])))
            except (KeyError, TypeError, ValueError):
                malformed_rows += 1
                continue

            if first_timestamp is None:
                first_timestamp = timestamp

            warmup_boundary = first_timestamp + warmup_seconds * 1000

            if timestamp < warmup_boundary:
                continue

            elapsed_values.append(elapsed)
            elapsed_sum += elapsed

            analyzed_start = (
                timestamp
                if analyzed_start is None
                else min(analyzed_start, timestamp)
            )

            completion_timestamp = timestamp + elapsed

            analyzed_completion_end = (
                completion_timestamp
                if analyzed_completion_end is None
                else max(
                    analyzed_completion_end,
                    completion_timestamp,
                )
            )

            if not _is_success(row, columns):
                error_count += 1

    if not elapsed_values:
        raise ValueError(
            f"{path}: no samples remain after warm-up"
        )

    if analyzed_start is None or analyzed_completion_end is None:
        raise RuntimeError(
            f"{path}: failed to derive analysis window"
        )

    elapsed_values.sort()

    analyzed_rows = len(elapsed_values)

    duration_seconds = max(
        (
            analyzed_completion_end
            - analyzed_start
        )
        / 1000.0,
        0.001,
    )

    return JMeterResult(
        path=display_path,
        warmup_seconds=warmup_seconds,
        total_rows=total_rows,
        analyzed_rows=analyzed_rows,
        malformed_rows=malformed_rows,
        duration_seconds=round_float(duration_seconds),
        achieved_rps=round_float(
            analyzed_rows / duration_seconds
        ),
        mean_ms=round_float(
            elapsed_sum / analyzed_rows
        ),
        p50_ms=round_float(
            percentile(elapsed_values, 50)
        ),
        p95_ms=round_float(
            percentile(elapsed_values, 95)
        ),
        p99_ms=round_float(
            percentile(elapsed_values, 99)
        ),
        p999_ms=round_float(
            percentile(elapsed_values, 99.9)
        ),
        max_ms=max(elapsed_values),
        error_count=error_count,
        error_rate_percent=round_float(
            100.0 * error_count / analyzed_rows
        ),
    )
