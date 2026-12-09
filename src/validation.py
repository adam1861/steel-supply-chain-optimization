"""Validation at the interactive solver boundary."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .data_loader import InputData


def validate_orders(orders: pd.DataFrame, data: InputData) -> list[str]:
    errors = []
    if orders.empty:
        return ["The order book must contain at least one order."]
    if not set(data.orders.columns).issubset(orders.columns):
        return ["Required order columns are missing."]
    if orders.ID.isna().any() or orders.ID.duplicated().any():
        errors.append("Order IDs must be present and unique.")
    for name in ["Tonnage", "Prix", "Epaisseur", "Largeur", "DueWeek"]:
        values = pd.to_numeric(orders[name], errors="coerce")
        if not np.isfinite(values).all():
            errors.append(f"{name} must contain finite numbers.")
        elif (values < 0).any() or (name != "Prix" and (values == 0).any()):
            errors.append(f"{name} is outside its permitted range.")
    weeks = pd.to_numeric(orders.DueWeek, errors="coerce")
    if not weeks.isin([1, 2, 3, 4]).all():
        errors.append("Delivery weeks must be integers from 1 to 4.")
    return errors
