# Experiment 2 — TCP Congestion Control Under Network Impairment

## Objective

Compare TCP CUBIC and TCP BBR under clean Gigabit Ethernet and controlled
network degradation introduced with Linux Traffic Control and NetEm.

## Canonical scenarios

| Scenario | Delay | Packet loss | Repetitions |
| :--- | :---: | :---: | :---: |
| CUBIC clean | none | none | 3 |
| BBR clean | none | none | 3 |
| CUBIC loss | none | 1% | 3 |
| BBR loss | none | 1% | 3 |
| CUBIC degraded | 50 ms | 2% | 3 |
| BBR degraded | 50 ms | 2% | 3 |

## Primary metric

Receiver throughput reported by iperf3 is used as the primary throughput
metric. Sender throughput, retransmissions, and mean RTT are retained as
supporting evidence.

## Interpretation

Both algorithms approached line rate in the clean environment. Under the
tested 50 ms delay and 2% packet-loss condition, BBR maintained substantially
higher throughput than CUBIC.

The BBR degraded-network runs also showed high run-to-run variability.
Accordingly, the public result reports mean, median, standard deviation, and
range instead of presenting one selected run as a deterministic result.
