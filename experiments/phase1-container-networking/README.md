# Experiment 1 — Container Network-Stack Overhead

## Objective

Measure the aggregate latency difference between three deployment modes:

1. Bare-metal Nginx
2. Nginx using Docker host networking
3. Nginx using Docker bridge networking

## Canonical campaign

- Configured load: 20,000 requests per second
- Repetitions: 3 runs per deployment mode
- Warm-up excluded from analysis: 35 seconds
- Primary metrics: achieved throughput, mean latency, P95, P99, P99.9,
  maximum latency, and error rate

## Interpretation boundary

JMeter records elapsed time at millisecond resolution. The reported
approximately 0.011 ms mean difference between Docker bridge and bare metal is
therefore an aggregate difference across millions of samples, not a direct
microsecond-resolution timestamp measurement.

The experiment supports a limited conclusion: container networking introduced
a small mean-latency difference under the tested workload, while P99 remained
indistinguishable at JMeter's millisecond resolution.
