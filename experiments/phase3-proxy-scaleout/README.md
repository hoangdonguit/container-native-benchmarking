# Experiment 3 — Reverse-Proxy Overhead and Fixed-Budget Scale-Out

## Objective

Evaluate whether introducing HAProxy and splitting backend capacity across two
Nginx instances improves performance when every architecture receives the same
total CPU quota.

## Canonical architectures

| ID | Architecture | CPU quota allocation | Total quota |
| :---: | :--- | :--- | :---: |
| A | Direct Nginx | Nginx: 3.0 CPU | 3.0 CPU |
| B | HAProxy with one Nginx backend | HAProxy: 1.0; Nginx: 2.0 | 3.0 CPU |
| C | HAProxy with two Nginx backends | HAProxy: 1.0; Nginx: 1.0 + 1.0 | 3.0 CPU |

The campaign used the same 75 KiB static response fixture for all three
architectures.

## Canonical campaign

- Configured loads: 300, 480, and 840 requests per second
- Repetitions: 5 runs per architecture and load level
- JMeter warm-up excluded from analysis: 35 seconds
- HTTP errors observed: 0
- Primary comparison: achieved throughput and P99 latency

## Canonical result

| Load | Case A P99 median | Case B P99 median | Case C P99 median |
| :---: | :---: | :---: | :---: |
| 300 RPS | 4.00 ms | 75.00 ms | 81.00 ms |
| 480 RPS | 4.00 ms | 64.06 ms | 78.00 ms |
| 840 RPS | 6.00 ms | 58.00 ms | 65.40 ms |

All architectures sustained the configured request rates. Direct Nginx
produced the lowest P99 latency throughout the canonical campaign.

Introducing HAProxy increased tail latency under the tested workload.
Splitting the same two-CPU backend quota across two one-CPU Nginx instances
did not consistently improve throughput or P99 latency compared with one
two-CPU backend.

This is retained as a negative result:

> Horizontal scaling is not inherently a performance optimization. It helps
> only when the backend is the active bottleneck and the benefit of parallelism
> exceeds proxy, scheduling, and network overhead.

## Important interpretation boundary

The Nginx configuration used one worker process per container:

```nginx
worker_processes 1;
```

Consequently, the configured CPU values represent cgroup quota ceilings rather
than proof that a single Nginx process used all allocated CPU cores.

This campaign should therefore be interpreted as a comparison of the measured
architectures under fixed resource ceilings, not as a general multi-core Nginx
scaling benchmark.

HAProxy may still provide operational value through backend health checks,
traffic distribution, failover support, and maintenance isolation. The
experiment only shows that it did not produce a latency or throughput
improvement for this specific workload.

## Portable configuration

The public Compose files use repository-relative bind mounts and include the
benchmark fixture directly in this directory.

Validate each file:

```bash
docker compose \
  -f experiments/phase3-proxy-scaleout/compose/case-a-direct-nginx.yml \
  config --quiet

docker compose \
  -f experiments/phase3-proxy-scaleout/compose/case-b-proxy-single-backend.yml \
  config --quiet

docker compose \
  -f experiments/phase3-proxy-scaleout/compose/case-c-proxy-dual-backend.yml \
  config --quiet
```

Start one architecture at a time:

```bash
docker compose \
  -f experiments/phase3-proxy-scaleout/compose/case-a-direct-nginx.yml \
  up -d
```

Verify the workload endpoint:

```bash
curl --fail http://127.0.0.1:8080/health
curl --fail --output /dev/null http://127.0.0.1:8080/test
```

Stop the active architecture before starting another one because all cases
publish port `8080`:

```bash
docker compose \
  -f experiments/phase3-proxy-scaleout/compose/case-a-direct-nginx.yml \
  down
```
