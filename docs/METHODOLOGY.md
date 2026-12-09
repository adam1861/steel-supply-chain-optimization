# Model and interpretation

SteelPlan is an academic four-week steel order acceptance and production scheduling case study. It uses the original workbook `Donnees_MaghrebSteel.xlsx`; the original French report is [Rapport.pdf](../Rapport.pdf). This repository does not assert company affiliation, deployment in a factory, or realized financial impact.

## Formulation

Each admissible option combines an order, industrial route, production stage schedule and delivery week. A binary variable chooses the option. At most one option may be chosen per order. The objective sums option contribution margins, with interprocess inventory holding costs deducted separately. Option margins incorporate HRC purchases, process costs and yields, scrap/downturn effects, delivery delay penalties and finished-stock carrying costs as implemented in `src/model.py`.

Constraints cover:

- HRC supply by grade across the horizon;
- capacity by line, product family and week, adjusted for downtime;
- finished inventory minimum and maximum balances;
- grade-specific pickled stock and aggregated interprocess balances;
- optional campaigns with a minimum 100-tonne batch and at most one family per line/week.

The default permits stages in different weeks. Campaign mode uses same-week routes by default, so comparison with the base case changes both campaign restrictions and stage timing. The CLI additionally solves continuous relaxations for bounds and sensitivity diagnostics.

## Process assumptions

Seven lines are modeled: PK, CRMA, CRMB, BAF, SKP, LGA and LGB. Product families are HRC DEC, CRC, HDG, PPGI and BACR. Quarto is outside the main flow. For applicable downstream routes, thickness below 0.6 mm is assigned to LGA and thickness above 0.6 mm to LGB. Exactly 0.6 mm currently has no such downstream route. PPGI is LGA-only, making thicker PPGI orders unroutable. Order priority labels are not acceptance constraints.

Capacity limits are family-specific; the base model does not combine their resource consumption into a single shared line-time budget. The dashboard heatmap displays the maximum family utilization per line/week, not a sum. Interprocess stocks are aggregated, so individual grade continuity is not enforced at every buffer. These simplifications matter before operational use.

## Solver evidence

PuLP calls CBC with a finite time budget. CBC/PuLP may expose an `Optimal` problem status for a feasible incumbent stopped on time. The application checks the solution status separately and validates constraints and variable bounds before exposing a live plan. No incumbent raises an explicit error. Historical CSV statuses predate this correction; archived MIP values are presented as feasible reference results without an optimality claim.

Archived base contribution margin is 33.2089 million MAD, with 50/66 orders accepted and 13,551/17,201 tonnes served (78.78%). These are optimization outputs, not incremental savings against a measured business baseline. Archive experiments may have different solve budgets from the public demo and need not reproduce bit for bit.

LP solutions can split order decisions and provide an upper bound for the maximization problem. Their dual values apply locally to the continuous relaxation. Integer-model duals and reduced costs are not reliable economic sensitivity estimates. The existing order acceptance report thresholds options at 0.5; it must not be used to interpret LP service rates. The public app intentionally offers executable integer scenarios only.

## Validation and reproducibility

`pytest` covers route boundaries, invalid interactive inputs, solver solution-status handling, a short solve and the dashboard. `tests/validate_solution.py` checks archived route admissibility, order uniqueness, exported capacity limits and formulas, HRC limits and inventory flags. This older validator cross-checks exported reports; it does not independently reconstruct every inventory balance from raw decisions. Live solver feasibility checks inspect all constructed constraints.

Dependencies are pinned in `requirements.txt`, and GitHub Actions runs lint, tests and archive validation on Python 3.11. Solver timing and branch-and-bound paths can vary by machine. The full CLI runs many scenarios and can take substantially longer than a single dashboard calculation.

## Data and licensing

The workbook and report were present in the original academic project. Their original provenance and redistribution terms are not documented here. The MIT license covers the repository's original code and documentation; it does not grant rights to third-party data, company names or source reports. No commercial or confidential provenance is asserted.
