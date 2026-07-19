from __future__ import annotations

import argparse
import hashlib
import xml.etree.ElementTree as ET
from pathlib import Path


REQUIRED_FILES = (
    "README.md",
    "Makefile",
    "pyproject.toml",
    "analysis/generate_results.py",
    "analysis/generate_figures.py",
    "analysis/validate_results.py",
    "analysis/validate_repository.py",
    "data/manifests/phase2-public-json.sha256",
    "data/manifests/canonical-raw-artifacts.sha256",
    "data/manifests/canonical-raw-artifacts.tsv",
    "docs/assets/lab-topology.png",
    "docs/data-management.md",
    "docs/methodology.md",
    "docs/limitations.md",
    "results/processed/phase1-summary.csv",
    "results/processed/phase2-summary.csv",
    "results/processed/phase3-summary.csv",
    "results/figures/phase1-network-mode-mean-latency.svg",
    "results/figures/phase2-degraded-throughput.svg",
    "results/figures/phase3-fixed-budget-p99.svg",
    "results/figures/benchmark-validity-jmeter-ceiling.svg",
)

TEXT_ROOTS = (
    "analysis",
    "data",
    "docs",
    "experiments",
    "results",
)

FORBIDDEN_PATH_FRAGMENTS = (
    "/" + "home/xuandong",
    "/" + "tmp/testfile",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate the public repository structure."
    )
    parser.add_argument("--repo-root", default=".")
    return parser.parse_args()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as file_obj:
        while chunk := file_obj.read(1024 * 1024):
            digest.update(chunk)

    return digest.hexdigest()


def verify_phase2_manifest(repo_root: Path) -> int:
    manifest = (
        repo_root
        / "data/manifests/phase2-public-json.sha256"
    )

    count = 0

    for line in manifest.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue

        expected, relative_path = line.split(None, 1)
        relative_path = relative_path.lstrip("*")
        path = repo_root / relative_path

        if not path.is_file():
            raise FileNotFoundError(
                f"Missing Phase 2 artifact: {relative_path}"
            )

        actual = sha256_file(path)

        if actual != expected:
            raise ValueError(
                f"Checksum mismatch: {relative_path}"
            )

        count += 1

    if count != 18:
        raise ValueError(
            f"Expected 18 Phase 2 artifacts, found {count}"
        )

    return count


def verify_svg_files(repo_root: Path) -> int:
    figures = sorted(
        (repo_root / "results/figures").glob("*.svg")
    )

    if len(figures) != 4:
        raise ValueError(
            f"Expected 4 SVG figures, found {len(figures)}"
        )

    for path in figures:
        ET.parse(path)

    return len(figures)



def verify_lf_line_endings(repo_root: Path) -> int:
    """Require LF-only line endings for generated tables."""
    paths = [
        (
            repo_root
            / "data/manifests/canonical-raw-artifacts.tsv"
        ),
        *sorted(
            (repo_root / "results/processed").glob("*.csv")
        ),
    ]

    for path in paths:
        data = path.read_bytes()

        if b"\r" in data:
            raise ValueError(
                "CR or CRLF line ending found in "
                f"{path.relative_to(repo_root)}"
            )

        if not data.endswith(b"\n"):
            raise ValueError(
                "Missing final LF in "
                f"{path.relative_to(repo_root)}"
            )

    return len(paths)

def verify_no_public_raw_logs(repo_root: Path) -> None:
    excluded_names = {
        ".git",
        ".local-audit",
        ".venv",
    }

    forbidden_files: list[Path] = []

    for path in repo_root.rglob("*"):
        if any(
            part in excluded_names
            for part in path.parts
        ):
            continue

        if path.is_file() and path.suffix in {".jtl", ".log"}:
            forbidden_files.append(
                path.relative_to(repo_root)
            )

    if forbidden_files:
        paths = "\n".join(
            f"  - {path}"
            for path in forbidden_files
        )
        raise ValueError(
            "Large raw/log artifacts remain in the public tree:\n"
            f"{paths}"
        )


def verify_portable_text(repo_root: Path) -> None:
    candidates: list[Path] = [
        repo_root / "README.md",
        repo_root / "Makefile",
        repo_root / "pyproject.toml",
    ]

    for root_name in TEXT_ROOTS:
        root = repo_root / root_name

        if root.is_dir():
            candidates.extend(
                path
                for path in root.rglob("*")
                if path.is_file()
                and path.suffix
                in {
                    ".md",
                    ".py",
                    ".yml",
                    ".yaml",
                    ".cfg",
                    ".json",
                }
            )

    for path in candidates:
        text = path.read_text(
            encoding="utf-8",
            errors="replace",
        )

        for fragment in FORBIDDEN_PATH_FRAGMENTS:
            if fragment in text:
                raise ValueError(
                    f"Machine-specific path in "
                    f"{path.relative_to(repo_root)}: "
                    f"{fragment}"
                )


def main() -> int:
    args = parse_args()
    repo_root = Path(args.repo_root).resolve()

    for relative_path in REQUIRED_FILES:
        path = repo_root / relative_path

        if not path.is_file():
            raise FileNotFoundError(
                f"Required public file is missing: {relative_path}"
            )

    phase2_count = verify_phase2_manifest(repo_root)
    figure_count = verify_svg_files(repo_root)
    lf_table_count = verify_lf_line_endings(repo_root)

    verify_no_public_raw_logs(repo_root)
    verify_portable_text(repo_root)

    print("Public repository validation: PASS")
    print(f"  Required files: {len(REQUIRED_FILES)}")
    print(f"  Phase 2 raw JSON files: {phase2_count}")
    print(f"  Valid SVG figures: {figure_count}")
    print(f"  LF-only generated tables: {lf_table_count}")
    print("  Public JTL/log files: 0")
    print("  Machine-specific paths: 0")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
