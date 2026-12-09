# SteelPlan — steel production decision support

[![Quality checks](https://github.com/adam1861/Projet-de-Recherche-Op-rationnelle/actions/workflows/ci.yml/badge.svg)](https://github.com/adam1861/Projet-de-Recherche-Op-rationnelle/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Optimization](https://img.shields.io/badge/Optimization-PuLP%20%2F%20CBC-087f70)
[![License: MIT](https://img.shields.io/badge/Code%20license-MIT-blue.svg)](LICENSE)

**Which orders should a steel producer accept when material, capacity and delivery windows compete?** SteelPlan turns that question into a mixed-integer optimization model and an interactive scenario dashboard.

An academic operations research case study inspired by Maghreb Steel, built with **Python, PuLP/CBC, pandas, Streamlit and Plotly**. It connects industrial routing rules, production planning, model validation and explainable decisions in one reproducible workflow.

**[Open the live dashboard →](https://steelplan-adam1861.onrender.com)** · [Model documentation](docs/METHODOLOGY.md) · [Original report (French)](Rapport.pdf)

The free Render service may take a moment to wake after inactivity.

![SteelPlan dashboard showing capacity utilization and accepted product volumes](docs/dashboard.png)

## At a glance

| Reference case | Archived result |
| --- | ---: |
| Planning horizon | 4 weeks |
| Process lines | 7 |
| Customer orders | 66 |
| Accepted orders | 50 |
| Served demand | 13,551 / 17,201 tonnes · 78.78% |
| Contribution margin | 33.21 million MAD |

These are feasible model outputs from the archived run, **not measured business savings or certified integer optima**. The app separates proven optimal solutions from time-limited incumbents. See [methodology and limitations](docs/METHODOLOGY.md).

## Explore the project

- **Interactive decision support:** inspect the reference plan immediately, edit order prices/quantities, change HRC costs or LGB downtime, and run CBC live.
- **Industrial modeling:** choose orders, process routes and production weeks under raw-material, capacity and inventory constraints; optionally enforce product campaigns.
- **Scenario analysis:** compare HRC +10%, a two-day LGB outage and an urgent order; the CLI also computes LP bounds and supply/cadence sensitivity experiments.
- **Auditable outputs:** inspect order-level decisions, production schedules, material usage and capacity bottlenecks; export CSV or batch Excel reports.
- **Engineering:** input checks, explicit solver-status handling, reproducible dependencies, regression tests and GitHub Actions.

## Run locally

Requires Python 3.11+ and a platform supported by PuLP's bundled CBC executable.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

The dashboard opens with archived reference results. Use **Scenario lab → Optimize scenario** to calculate a new plan. Browser session results survive widget changes. The public demo limits each solve to 60 seconds.

## Reproduce the analysis

```bash
# Full batch: multiple solves, each with its own time budget
python main.py --data Donnees_MaghrebSteel.xlsx --out outputs --time-limit 300

# Validate the archived base exports
python tests/validate_solution.py --out /tmp/validation.csv

# Development checks
pip install -r requirements-dev.txt
ruff check .
pytest -q
```

Generated outputs are ignored; selected historical CSVs remain versioned so the demo is usable without an initial solve. Full batch runs can take many minutes. Machine speed and solver budgets affect integer incumbents.

## How it works

```mermaid
flowchart LR
    A[Excel case workbook] --> B[Typed data loader]
    B --> C[Eligible routes and schedules]
    C --> D[PuLP mixed-integer model]
    D --> E[CBC solver]
    E --> F[Feasibility checks]
    F --> G[Streamlit dashboard]
    F --> H[CSV and Excel reports]
```

The model maximizes contribution margin while enforcing order uniqueness, routing eligibility, weekly capacity, HRC supply and inventory bounds. The default allows stages in different weeks. Campaign mode also changes stage timing, so its results require careful interpretation.

Important simplifications include deterministic inputs, aggregated interprocess stocks and family-specific capacity limits. Quarto is excluded; PPGI is LGA-only, and thickness rules can make some orders unroutable. LP dual values describe the relaxation, not exact integer sensitivity. Read [the full assumptions](docs/METHODOLOGY.md) before interpreting results.

## Repository map

```text
app.py                      Interactive scenario dashboard
main.py                     Batch scenario analysis and exports
src/data_loader.py          Workbook parsing and input structures
src/model.py                Routes, MILP, solver and reporting
src/validation.py           Interactive input validation
tests/                      Regression and feasibility checks
outputs/                    Selected archived reference CSVs
docs/                       Methodology and deployment notes
Donnees_MaghrebSteel.xlsx    Original academic input workbook
Rapport.pdf                 Original French project report
```

The original study and source workbook are in French; the portfolio dashboard and documentation are in English for accessibility to international reviewers.

## Author and license

Built by [Adam Lachkar](https://github.com/adam1861). Original code and new documentation are available under the [MIT License](LICENSE). The workbook and original report retain their source rights; their provenance and redistribution terms are not documented in the original project. Company names are used for case-study context, without affiliation or endorsement.

See [contributing](CONTRIBUTING.md) and [deployment details](docs/DEPLOYMENT.md).
