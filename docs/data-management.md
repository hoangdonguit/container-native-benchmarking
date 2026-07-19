# Data Management and Result Selection

## Canonical datasets

The repository uses the following canonical campaigns:

- Phase 1: three 20K-RPS runs for bare metal, Docker host networking, and
  Docker bridge networking.
- Phase 2: three iperf3 runs for each CUBIC and BBR network condition.
- Phase 3: the `vfinal2` fixed-budget A/B/C campaign with five runs at
  300, 480, and 840 RPS.
- Benchmark-validity case study: the JMeter campaign capped near 5,000 RPS.

## Excluded headline datasets

Earlier Phase 3 files named with `v2`, `v3`, `v4`, and the older Case 8/9/10
scheme were part of iterative troubleshooting. They are excluded from the
headline results because their configuration lineage is incomplete or because
they belong to a superseded experiment design.

The 400/800/1200-RPS A/B/C campaign is retained outside the public result path
as an exploratory higher-load campaign. Its configuration files were modified
after the run timestamps, so it is not treated as the primary reproducible
dataset.

## Raw-data policy

Large JMeter artifacts are stored outside Git. Before restructuring, the
complete working tree and Git history were copied to a verified external
archive. SHA-256 manifests identify the canonical raw files.

Small iperf3 JSON artifacts are committed because they are compact and allow
the complete Phase 2 analysis to be reproduced directly from the repository.
