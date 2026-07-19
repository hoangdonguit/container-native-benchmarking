# Limitations and Interpretation Boundaries

## Environment specificity

The results describe one two-machine, Gigabit-Ethernet lab. They must not be
generalized directly to other processors, kernels, NICs, storage devices,
container runtimes, or network topologies.

## JMeter time resolution

JMeter elapsed-time samples are stored in milliseconds. Sub-millisecond
differences in aggregate means are useful for comparison across large sample
sets but are not direct microsecond-resolution timestamp measurements.

## Network impairment

Delay and packet loss were introduced synthetically with Linux NetEm. Real
wide-area networks may exhibit correlated loss, reordering, jitter, asymmetric
paths, and changing queue behavior not represented by the lab.

## TCP repetitions

Phase 2 contains three runs per condition. The degraded BBR result showed high
variability, so mean throughput alone is insufficient. Median, standard
deviation, coefficient of variation, and range must be considered together.

Clean and degraded campaigns may also use different iperf3 parallel-stream
settings. Comparisons are strongest between CUBIC and BBR under the same
network condition.

## Fixed-budget scale-out

The Phase 3 Nginx configuration used one worker process per container. A CPU
quota of two or three CPUs therefore represents an upper cgroup limit, not
evidence that a single Nginx process used all available cores.

The test serves a static 75 KiB response. Results may differ for dynamic
applications, TLS termination, compression, upstream services, or larger
connection counts.

HAProxy remains a single proxy instance in the experiment. The design does not
eliminate every availability single point of failure.

## Invalidated saturation campaign

The attempted saturation experiment reached a JMeter throughput-controller
ceiling near 5,000 RPS. It cannot establish the backend saturation point or
validate the original hockey-stick conclusion.

## Public raw-data boundary

Multi-gigabyte JMeter artifacts and execution logs are stored outside Git.
Public users can validate processed result structure and regenerate figures,
but full raw regeneration requires access to the external dataset.
