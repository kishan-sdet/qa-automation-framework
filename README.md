# QA Automation Framework

![ci](https://github.com/kishan-sdet/qa-automation-framework/actions/workflows/ci.yml/badge.svg)

A small but complete test automation framework in **Python**, showing API, UI, data-pipeline and performance testing with **CI on GitHub Actions**.

## What it covers

| Area | Tools | Where |
|------|-------|-------|
| REST API testing | PyTest, requests, parametrized tests, reusable client | `tests/api/` |
| UI testing | Playwright (Python), Page Object Model | `tests/ui/`, `framework/pages.py` |
| Data-pipeline validation | PyTest: decompress, parse, filter, map, tag, enrich, dead-letter queue | `tests/pipeline/`, `framework/event_pipeline.py` |
| Performance testing | Locust (light load) | `performance/locustfile.py` |
| CI | GitHub Actions: parallel jobs, HTML report artifacts, manual performance job | `.github/workflows/ci.yml` |
| Packaging | Dockerfile | `Dockerfile` |

## Test design highlights

- **Boundary-value tests** for the severity filter (just below, on, and above the threshold).
- **Negative tests**: invalid JSON, missing required fields, unknown severity, unsupported encoding.
- **Routing checks**: every event ends in exactly one place (`ready`, `dlq` or `dropped`).
- **Batch test**: 10,000 events processed completely within a time budget.
- **Fixtures** (`tests/conftest.py`) keep tests short; markers (`api`, `ui`, `pipeline`, `smoke`) let you run any slice.
- A real bug was caught while writing the tests: events with a missing or unknown severity were silently filtered out instead of going to the dead-letter queue. The fix and its regression tests are in the repo.

## Project layout

```
framework/       config, API client, page objects, demo event pipeline
tests/api/       REST API tests (JSONPlaceholder)
tests/ui/        browser tests (saucedemo.com demo shop)
tests/pipeline/  data-pipeline validation tests
performance/     Locust load test
.github/         CI workflow
```

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium          # only needed for UI tests

pytest -m "api or pipeline"          # fast, no browser
pytest -m ui                         # browser tests
pytest -m smoke                      # quick sanity subset
pytest                               # everything (HTML report in reports/report.html)

# optional light load test
locust -f performance/locustfile.py --headless -u 5 -r 1 -t 30s --host https://jsonplaceholder.typicode.com
```

Settings can be overridden with environment variables: `API_BASE_URL`, `UI_BASE_URL`, `REQUEST_TIMEOUT`.

## Docker

```bash
docker build -t qa-framework .
docker run --rm qa-framework                                  # api + pipeline tests
docker run --rm qa-framework pytest -m ui                     # UI tests
```

## Notes

- The event pipeline in `framework/event_pipeline.py` is an **original, simplified demo** written for this project. It contains no code or data from any employer.
- API and UI tests use public demo services ([JSONPlaceholder](https://jsonplaceholder.typicode.com), [Sauce Demo](https://www.saucedemo.com)), so they can fail if those sites are down.
