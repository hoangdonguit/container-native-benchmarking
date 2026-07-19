# Canonical Analysis Pipeline

This package replaces the experiment-specific legacy parsers with one
reproducible analysis pipeline.

## Design principles

- Analyze every run independently before aggregation.
- Exclude a configurable JMeter warm-up window.
- Calculate throughput from the first analyzed request start to the final
  analyzed request completion.
- Use receiver throughput as the primary iperf3 throughput metric.
- Report mean, median, sample standard deviation, minimum, and maximum across
  repeated runs.
- Fail explicitly when a required input is missing or malformed.
- Avoid machine-specific paths in committed files.
- Use only the Python standard library.

## Public validation

A repository clone contains the processed CSV results, small Phase 2 iperf3
JSON files, SVG figures, configuration files, and result validator.

Run:

```bash
make public-check
```

This compiles the analysis package, regenerates figures from committed
processed CSV files, and validates the published result structure.

## Full raw-data regeneration

Large JMeter JTL files are stored outside Git. To regenerate all processed
results, provide a directory containing this layout:

```text
RAW_DATA_ROOT/
└── results/
    ├── raw/
    ├── raw_vfinal2/
    └── archive_jmeter_limit/
```

Run directly:

```bash
python3 -m analysis.generate_results \
  --raw-data-root /path/to/raw-data
```

Or:

```bash
make full-check RAW_DATA_ROOT=/path/to/raw-data
```

The local development environment may store this path in the ignored file
`.benchmark-data-root`.

## Generate figures only

```bash
python3 -m analysis.generate_figures
```

The SVG figure generator reads the processed CSV files and requires no plotting
dependency.

## Validate published results

```bash
python3 -m analysis.validate_results
```
