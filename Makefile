.RECIPEPREFIX := >

PYTHON ?= python3
RAW_DATA_ROOT ?= $(shell if test -f .benchmark-data-root; then cat .benchmark-data-root; else printf '.'; fi)

.PHONY: compile verify-public-data results figures validate repository-check compose-config public-check full-check check

compile:
> $(PYTHON) -m compileall -q analysis

verify-public-data:
> sha256sum --check data/manifests/phase2-public-json.sha256

results:
> $(PYTHON) -m analysis.generate_results --raw-data-root "$(RAW_DATA_ROOT)"

figures:
> $(PYTHON) -m analysis.generate_figures

validate:
> $(PYTHON) -m analysis.validate_results

repository-check:
> $(PYTHON) -m analysis.validate_repository

compose-config:
> @if docker compose version >/dev/null 2>&1; then \
>   docker compose -f experiments/phase3-proxy-scaleout/compose/case-a-direct-nginx.yml config --quiet && \
>   docker compose -f experiments/phase3-proxy-scaleout/compose/case-b-proxy-single-backend.yml config --quiet && \
>   docker compose -f experiments/phase3-proxy-scaleout/compose/case-c-proxy-dual-backend.yml config --quiet && \
>   echo "Docker Compose validation: PASS"; \
> elif command -v docker-compose >/dev/null 2>&1; then \
>   docker-compose -f experiments/phase3-proxy-scaleout/compose/case-a-direct-nginx.yml config --quiet && \
>   docker-compose -f experiments/phase3-proxy-scaleout/compose/case-b-proxy-single-backend.yml config --quiet && \
>   docker-compose -f experiments/phase3-proxy-scaleout/compose/case-c-proxy-dual-backend.yml config --quiet && \
>   echo "Docker Compose validation: PASS"; \
> else \
>   echo "Docker Compose is unavailable; configuration validation skipped."; \
> fi

public-check: compile verify-public-data figures validate repository-check

full-check: compile results verify-public-data figures validate repository-check

check: public-check
