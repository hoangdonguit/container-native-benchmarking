# Processed Benchmark Results

This directory contains the version-controlled outputs generated from the
canonical benchmark datasets.

## Files

| File | Description |
| :--- | :--- |
| `phase1-per-run.csv` | Per-run JMeter metrics for the three network modes |
| `phase1-summary.csv` | Three-run aggregate statistics for each network mode |
| `phase2-per-run.csv` | Per-run iperf3 metrics for all TCP scenarios |
| `phase2-summary.csv` | Three-run aggregate TCP statistics |
| `phase3-per-run.csv` | Per-run JMeter metrics for the fixed-budget proxy experiment |
| `phase3-summary.csv` | Five-run aggregate statistics by architecture and load |
| `benchmark-validity-jmeter-ceiling.csv` | Audited output from the invalidated saturation campaign |
| `generation-manifest.json` | Analysis policy, dataset counts, and input-manifest hashes |

## Statistical policy

Every run is analyzed independently before aggregation.

Cross-run summaries report:

- run count;
- total analyzed samples where applicable;
- arithmetic mean;
- median;
- sample standard deviation;
- minimum;
- maximum;
- coefficient of variation for selected metrics.

No individual favorable run is selected as the headline result when repeated
runs are available.

## Phase 1 summary

| Mode | Runs | Mean RPS | Mean latency | Median P99 |
| :--- | :---: | :---: | :---: | :---: |
| Bare-metal Nginx | 3 | 19,999.56 | 0.1507 ms | 1.00 ms |
| Docker host networking | 3 | 19,999.75 | 0.1608 ms | 1.00 ms |
| Docker bridge networking | 3 | 19,999.84 | 0.1620 ms | 1.00 ms |

The approximately `0.0113 ms` bridge-versus-bare-metal difference is an
aggregate mean difference, not a direct microsecond-resolution measurement.

## Phase 2 summary

| Scenario | Mean receiver Mbps | Median | SD | CV |
| :--- | :---: | :---: | :---: | :---: |
| CUBIC clean | 941.41 | 941.43 | 0.04 | 0.00% |
| BBR clean | 940.09 | 940.19 | 0.16 | 0.02% |
| CUBIC, 1% loss | 941.09 | 941.22 | 0.24 | 0.03% |
| BBR, 1% loss | 929.60 | 929.51 | 0.54 | 0.06% |
| CUBIC, 50 ms + 2% loss | 4.99 | 5.19 | 0.41 | 8.22% |
| BBR, 50 ms + 2% loss | 439.26 | 525.70 | 208.25 | 47.41% |

The degraded BBR result is directionally much stronger than CUBIC but also
highly variable across runs.

## Phase 3 summary

Median P99 across five runs:

| Load | Direct Nginx | HAProxy + one backend | HAProxy + two backends |
| :---: | :---: | :---: | :---: |
| 300 RPS | 4.00 ms | 75.00 ms | 81.00 ms |
| 480 RPS | 4.00 ms | 64.06 ms | 78.00 ms |
| 840 RPS | 6.00 ms | 58.00 ms | 65.40 ms |

The proxy architectures sustained the configured load but did not improve P99
latency under the tested equal-CPU design.

## Invalidated saturation campaign

The observed throughput plateau aligned with the JMeter throughput-controller
limit near `5,000 RPS`.

The CSV remains public because it documents why the original saturation claim
was rejected.

## Raw-data availability

The complete Phase 2 raw JSON is committed.

Large Phase 1, Phase 3, and invalidated-campaign JTL files are held outside Git.
Their SHA-256 checksums and sizes are recorded in
`../data/manifests/canonical-raw-artifacts.tsv`.
