from pathlib import Path
from unittest.mock import patch

import pandas as pd
import pulp
import pytest
from streamlit.testing.v1 import AppTest

from src.data_loader import load_data
from src.model import allowed_routes, solve_model
from src.validation import validate_orders

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def data():
    return load_data(ROOT / "Donnees_MaghrebSteel.xlsx")


@pytest.mark.parametrize("thickness,line", [(0.5, "LGA"), (0.7, "LGB")])
def test_galvanizing_routes(thickness, line):
    routes = allowed_routes(pd.Series({"Famille": "HDG", "Epaisseur": thickness}))
    assert routes
    assert all(line in route.lines for route in routes)
    assert all(({"LGA", "LGB"} - {line}).isdisjoint(route.lines) for route in routes)


def test_ppgi_thick_and_boundary_unroutable():
    for family, thickness in [("PPGI", 0.7), ("HDG", 0.6), ("Quarto", 0.5)]:
        assert not allowed_routes(pd.Series({"Famille": family, "Epaisseur": thickness}))


def test_input_validation(data):
    assert not validate_orders(data.orders, data)
    for column, value in [("Tonnage", -1), ("Prix", float("inf")), ("DueWeek", 1.5)]:
        orders = data.orders.copy()
        orders[column] = orders[column].astype(float)
        orders.loc[0, column] = value
        assert validate_orders(orders, data)
    assert validate_orders(data.orders.iloc[:0], data)
    duplicate = data.orders.copy()
    duplicate.loc[1, "ID"] = duplicate.loc[0, "ID"]
    assert validate_orders(duplicate, data)


def test_no_solution_is_not_reported_as_plan(data):
    def fail(problem, solver):
        problem.status = pulp.LpStatusNotSolved
        problem.sol_status = pulp.LpSolutionNoSolutionFound
    with patch.object(pulp.LpProblem, "solve", fail):
        with pytest.raises(ValueError, match="No usable solution"):
            solve_model(data, time_limit=1)


def test_live_solution_and_status(data):
    # A relaxation provides a fast, feasible solver integration test.
    result = solve_model(data, relax=True, time_limit=10)
    assert result.status == "Optimal"
    assert result.objective > 0
    assert (result.capacity.used_t <= result.capacity.capacity_t + 1e-4).all()
    assert (result.hrc.used_t <= result.hrc.available_t + 1e-4).all()
    original = pulp.LpProblem.solve
    def incumbent(problem, solver):
        original(problem, solver)
        problem.status = pulp.LpStatusOptimal
        problem.sol_status = pulp.LpSolutionIntegerFeasible
    with patch.object(pulp.LpProblem, "solve", incumbent):
        result = solve_model(data, relax=True, time_limit=10)
    assert result.status == "Feasible (optimality not proven)"


def test_dashboard_reference_and_rerun():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not app.exception
    assert app.metric[0].value == "33.21 MMAD"
    app.radio[0].set_value("Accepted").run()
    assert not app.exception
    assert app.metric[2].value == "50 / 66"
