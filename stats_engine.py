"""
Statistical trend analysis for monthly NASA POWER climate series.

Winter years use the DJF convention: December belongs to the following year.
Incomplete seasons are excluded so the first/last partial season cannot skew
the annual means or trend tests.
"""

from typing import Any, Dict

import numpy as np
import pandas as pd
from scipy import stats
import pymannkendall as mk


def analyze_trend(
    df: pd.DataFrame,
    variable_col: str,
    start_year: int,
    end_year: int,
    season: str = "All Year",
) -> Dict[str, Any]:
    """Aggregate complete calendar/season years and estimate a linear trend."""
    if end_year < start_year:
        raise ValueError("End year must be on or after start year.")

    is_winter = "Winter" in season
    is_summer = "Summer" in season
    first_source_year = start_year - 1 if is_winter else start_year

    filtered = df[
        (df["Year"] >= first_source_year) & (df["Year"] <= end_year)
    ].copy()

    if is_winter:
        filtered = filtered[filtered["Month"].isin([12, 1, 2])].copy()
        filtered["TrendYear"] = filtered["Year"] + (filtered["Month"] == 12).astype(int)
    elif is_summer:
        filtered = filtered[filtered["Month"].isin([6, 7, 8])].copy()
        filtered["TrendYear"] = filtered["Year"]
    else:
        filtered["TrendYear"] = filtered["Year"]

    filtered = filtered[
        (filtered["TrendYear"] >= start_year)
        & (filtered["TrendYear"] <= end_year)
    ].copy()

    expected_months = 3 if (is_winter or is_summer) else 12
    filtered["Days"] = pd.to_datetime(
        filtered["Year"].astype(str) + "-" + filtered["Month"].astype(str) + "-01"
    ).dt.days_in_month
    filtered["WeightedValue"] = filtered[variable_col] * filtered["Days"]

    grouped = filtered.groupby("TrendYear").agg(
        MonthCount=("Month", "nunique"),
        WeightedValue=("WeightedValue", "sum"),
        DayCount=("Days", "sum"),
    )
    grouped = grouped[grouped["MonthCount"] == expected_months]
    if len(grouped) < 3:
        raise ValueError("At least three complete annual or seasonal values are required.")

    annual_df = pd.DataFrame({
        "Year": grouped.index.astype(int),
        variable_col: grouped["WeightedValue"].to_numpy() / grouped["DayCount"].to_numpy(),
    }).reset_index(drop=True)

    years = annual_df["Year"].to_numpy(dtype=float)
    values = annual_df[variable_col].to_numpy(dtype=float)
    n = len(years)

    res = stats.linregress(years, values)
    slope = float(res.slope)
    intercept = float(res.intercept)
    regression_line = intercept + slope * years

    # Student-t intervals account for estimating the slope from a finite series.
    degrees_freedom = n - 2
    critical_t = float(stats.t.ppf(0.975, degrees_freedom))
    slope_margin = critical_t * float(res.stderr)
    ci_95_bounds = (slope - slope_margin, slope + slope_margin)

    # Confidence interval for the fitted mean response at each year (not a
    # prediction interval for a future observation).
    x_mean = float(np.mean(years))
    sxx = float(np.sum((years - x_mean) ** 2))
    residual_std_error = float(np.sqrt(np.sum((values - regression_line) ** 2) / degrees_freedom))
    fit_se = residual_std_error * np.sqrt(1 / n + ((years - x_mean) ** 2 / sxx))
    ci_fit_lower = regression_line - critical_t * fit_se
    ci_fit_upper = regression_line + critical_t * fit_se

    annual_df["Regression"] = regression_line

    mk_result = mk.original_test(values)
    mk_trend = str(mk_result.trend)
    mk_p_value = float(mk_result.p)
    linear_p_value = float(res.pvalue)

    return {
        "annual_df": annual_df,
        "regression_line": regression_line.tolist(),
        "ci_fit_lower": ci_fit_lower.tolist(),
        "ci_fit_upper": ci_fit_upper.tolist(),
        "slope": slope,
        "slope_per_decade": slope * 10,
        "intercept": intercept,
        "r_value": float(res.rvalue),
        "r_squared": float(res.rvalue ** 2),
        "ci_95_bounds": ci_95_bounds,
        "linear_p_value": linear_p_value,
        "p_value": linear_p_value,
        "mk_trend": mk_trend,
        "mk_p_value": mk_p_value,
        "is_significant": bool(linear_p_value < 0.05 and mk_p_value < 0.05),
    }
