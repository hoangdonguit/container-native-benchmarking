# Benchmark Validity Case Study — JMeter Throughput Ceiling

## Original intention

The original campaign attempted to locate a backend saturation point by
increasing JMeter virtual users.

## Audit finding

The JMeter test plan used a default throughput value of 300,000 requests per
minute, equivalent to 5,000 requests per second.

Using the canonical 35-second warm-up exclusion, achieved throughput
approached the configured ceiling instead of continuing to increase:

- 50 virtual users: approximately 2.36K–2.42K requests per second
- 100 virtual users: approximately 4.70K–4.82K requests per second
- 200 virtual users: approximately 5.00K requests per second
- 500 virtual users: approximately 5.00K requests per second

## Verdict

The campaign cannot be used as evidence of backend saturation. Increasing
virtual users primarily changed concurrency while offered throughput remained
bounded by the load-generator configuration.

The result is therefore retained as a benchmarking-validity lesson rather than
a successful performance result.

## Lesson

A valid saturation test must independently verify:

1. configured target load;
2. achieved offered load;
3. load-generator CPU and network capacity;
4. backend utilization;
5. latency and error behavior;
6. whether the observed ceiling belongs to the client or the system under test.
