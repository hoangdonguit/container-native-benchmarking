from __future__ import annotations

import json
import statistics
from dataclasses import asdict, dataclass
from pathlib import Path

from .statistics_utils import round_float


@dataclass(frozen=True)
class IperfResult:
    path: str
    duration_seconds: float
    sender_mbps: float
    receiver_mbps: float
    retransmits: int
    mean_rtt_ms: float | None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def analyze_iperf_file(
    path: Path,
    *,
    display_path: str,
) -> IperfResult:
    """Read one iperf3 JSON result."""
    with path.open(
        "r",
        encoding="utf-8",
    ) as file_obj:
        payload = json.load(file_obj)

    end = payload.get("end", {})
    sent = end.get("sum_sent", {})
    received = end.get("sum_received", {})

    sender_bps = float(
        sent.get("bits_per_second", 0.0) or 0.0
    )

    receiver_bps = float(
        received.get(
            "bits_per_second",
            sender_bps,
        )
        or 0.0
    )

    duration_seconds = float(
        received.get(
            "seconds",
            sent.get("seconds", 0.0),
        )
        or 0.0
    )

    retransmits = int(
        sent.get("retransmits", 0) or 0
    )

    rtt_values_ms: list[float] = []

    for stream in end.get("streams", []):
        if not isinstance(stream, dict):
            continue

        sender = stream.get("sender", {})

        if not isinstance(sender, dict):
            continue

        mean_rtt = sender.get("mean_rtt")

        if mean_rtt is not None:
            # iperf3 TCP RTT values are reported in microseconds.
            rtt_values_ms.append(
                float(mean_rtt) / 1000.0
            )

    return IperfResult(
        path=display_path,
        duration_seconds=round_float(
            duration_seconds
        ),
        sender_mbps=round_float(
            sender_bps / 1_000_000.0
        ),
        receiver_mbps=round_float(
            receiver_bps / 1_000_000.0
        ),
        retransmits=retransmits,
        mean_rtt_ms=(
            round_float(
                statistics.fmean(rtt_values_ms)
            )
            if rtt_values_ms
            else None
        ),
    )
