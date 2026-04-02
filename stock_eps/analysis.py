"""EPS transformations and quarterly summaries used in the notebook."""

from __future__ import annotations

import calendar

import pandas as pd
from IPython.display import display


def build_eps_frame(df_merged: pd.DataFrame, *, show_display: bool = True) -> pd.DataFrame:
    """EPS history with YoY % change; does not mutate ``df_merged`` (fixes index in-place bug)."""
    work = df_merged.copy()
    work = work.set_index("reportedDate")
    eps = work.loc[:, ["reportedEPS", "estimatedEPS"]].copy()
    eps["reportedEPS"] = eps["reportedEPS"].fillna(eps["estimatedEPS"])
    eps = eps[["reportedEPS"]].astype({"reportedEPS": float})

    eps["percentage_change"] = eps["reportedEPS"].pct_change(periods=4)
    positive_indices = eps.loc[
        (eps["reportedEPS"] > 0) & (eps["reportedEPS"].shift(4) < 0)
    ].index
    eps.loc[positive_indices, "percentage_change"] = eps.loc[
        positive_indices, "percentage_change"
    ].abs()
    eps["percentage_change"] = (eps["percentage_change"] * 100).round(2)

    if show_display:
        view = eps.iloc[::-1].transpose()
        display(view)
    return eps


def quarterly_eps_averages(eps_frame: pd.DataFrame) -> pd.DataFrame:
    """Table of mean EPS by inferred quarter bucket (original notebook logic)."""
    df = eps_frame.copy()
    df["quarter_groupings"] = df.reset_index().index % 4 + 1
    grouped = df.groupby("quarter_groupings")

    rows = []
    for num in range(1, 5):
        sub = grouped.get_group(num)
        eps_mean = round(sub["reportedEPS"].mean(), 2)
        month_name = calendar.month_name[sub.index.month.value_counts().idxmax()]
        rows.append({"Month": month_name, "EPS_mean": eps_mean})

    result_df = pd.DataFrame(rows)
    text = "All Time Quarterly EPS Averages:"
    formatted = f"\033[1;4m{text}\033[0m"
    print(f"{formatted}")
    result_df["Month_Number"] = pd.to_datetime(
        result_df["Month"], format="%B"
    ).dt.month
    result_df = result_df.sort_values(by="Month_Number").set_index("Month")
    display(result_df)
    return result_df
