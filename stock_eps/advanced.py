"""Extended notebook analysis: EPS seasonality, YoY panels, correlation, cash flows."""

from __future__ import annotations

import math

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import scipy.stats as stats
from IPython.display import display

from stock_eps.plots import plot_avg_stock_mom_pct_by_calendar_month


def eps_cycle_by_fiscal_month(df_merged: pd.DataFrame) -> pd.DataFrame:
    """Mean QoQ EPS change by calendar month of fiscal period end (original ``EPS_cycle``)."""
    sub = df_merged[
        ["fiscalDateEnding", "4. close", "reportedEPS", "reportedEPS_diff"]
    ].copy()
    sub["reportedEPS"] = sub["reportedEPS"].astype(float)
    sub["_fiscal_month"] = sub["fiscalDateEnding"].dt.month
    return (
        sub.groupby("_fiscal_month", as_index=False)[["reportedEPS_diff"]]
        .mean()
        .rename(columns={"_fiscal_month": "fiscal_month"})
    )


def plot_eps_change_by_year(
    df_merged: pd.DataFrame,
    column: str = "reportedEPS_diff",
) -> None:
    """One subplot per calendar year (original ``plot_change``)."""
    frame = df_merged.copy()
    years = sorted(frame["fiscalDateEnding"].dt.year.unique())
    if not years:
        print("No years to plot.")
        return

    n_years = len(years)
    n_cols = min(n_years, 6)
    n_rows = (n_years - 1) // n_cols + 1

    fig, axs = plt.subplots(n_rows, n_cols, figsize=(15, 2 * n_rows))
    axs = np.atleast_2d(np.asarray(axs))

    for i, yr in enumerate(years):
        subset = frame.loc[frame["fiscalDateEnding"].dt.year == yr]
        row, col_idx = i // n_cols, i % n_cols
        sns.lineplot(data=subset, x="reportedDate", y=column, ax=axs[row, col_idx])
        axs[row, col_idx].set_title(yr)
        axs[row, col_idx].set_xlabel(None)
        axs[row, col_idx].set_ylabel(None)
        for label in axs[row, col_idx].get_xticklabels():
            label.set_rotation(45)

    for j in range(n_years, n_rows * n_cols):
        fig.delaxes(axs[j // n_cols, j % n_cols])

    plt.tight_layout()
    plt.show()


def correlation_eps_yoy(df_merged: pd.DataFrame) -> pd.DataFrame:
    """
    For each consecutive year pair, Pearson correlation of ``reportedEPS_diff`` across
    matching fiscal months (pivot: fiscal month × year). More meaningful than the old
    notebook version, which never defined ``out`` and would not align series correctly.
    """
    sub = df_merged[
        ["fiscalDateEnding", "reportedEPS_diff"]
    ].copy()
    sub["reportedEPS_diff"] = pd.to_numeric(
        sub["reportedEPS_diff"], errors="coerce"
    )
    sub["_fy"] = sub["fiscalDateEnding"].dt.year
    sub["_fm"] = sub["fiscalDateEnding"].dt.month

    pivot = sub.pivot_table(
        index="_fm",
        columns="_fy",
        values="reportedEPS_diff",
        aggfunc="mean",
    )
    years = sorted(pivot.columns.astype(int))
    corr_list: list[float] = []
    year_list: list[int] = []

    for y_prev, y_curr in zip(years, years[1:]):
        if y_prev not in pivot.columns or y_curr not in pivot.columns:
            continue
        pair = pivot[[y_prev, y_curr]].dropna()
        if len(pair) < 2:
            continue
        try:
            r, _p = stats.pearsonr(
                pair[y_prev].astype(float),
                pair[y_curr].astype(float),
            )
            corr_list.append(float(r))
            year_list.append(int(y_curr))
        except (ValueError, TypeError):
            pass

    corr_frame = pd.DataFrame(
        corr_list, index=year_list, columns=["EPS correlation YoY"]
    )

    title = (
        "EPS YoY correlation: QoQ diff pattern vs prior year, aligned by fiscal month."
    )
    print(f"\033[1;4m{title}\033[0m")

    valid = [x for x in corr_list if not math.isnan(x)]
    if not valid:
        print("No valid correlation pairs (need overlapping non-NaN rows per year).")
        display(corr_frame)
        return corr_frame

    overall = sum(valid) / len(valid)
    print(f"\033[1;4m\nAverage correlation value for all years {round(overall, 2)}\033[0m")

    cut = min(max(int(round(0.60 * len(valid))), 0), len(valid) - 1)
    tail = valid[int(cut) :]
    if tail:
        tail_mean = sum(tail) / len(tail)
        print(
            f"\033[1;4mAverage correlation value of last {len(tail)} year bucket: "
            f"{round(tail_mean, 2)}\033[0m"
        )

    display(corr_frame)
    note = "\n** Actual EPS results typically announced ~1 month after fiscal date end **"
    print(f"\033[1;4m{note}\033[0m")
    return corr_frame


def plot_cash_flow_analysis(df_merged_2: pd.DataFrame) -> pd.DataFrame:
    """Bar cash-flow components over time with price overlay; returns YoY % change table."""
    cols = [
        "reportedDate",
        "operatingCashflow",
        "cashflowFromInvestment",
        "cashflowFromFinancing",
        "FreeCashFlow",
    ]
    df_sub = df_merged_2[cols].copy()
    df_sub = df_sub.iloc[:-1]

    df_long = pd.melt(
        df_sub,
        id_vars=["reportedDate"],
        var_name="Cash Flow",
        value_name="Amount",
    )
    fig, ax = plt.subplots(figsize=(24, 18))
    df_long.pivot(index="reportedDate", columns="Cash Flow", values="Amount").plot(
        kind="bar", ax=ax
    )
    plt.xlabel("")
    plt.ylabel("Amount", fontsize=25)
    plt.title("Cash Flows Over Time", fontsize=25)
    ax = plt.gca()
    ax.tick_params(axis="x", labelsize=20)
    for label in ax.get_xticklabels():
        label.set_rotation(45)
    ax.legend(fontsize="x-large")

    ax2 = ax.twinx()
    df_merged_2["4. close"].plot(ax=ax2, color="gray", alpha=0.5, label="Stock Price")
    ax2.set_ylabel("Stock Price", fontsize=25)

    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize="x-large")

    plt.tight_layout()
    plt.show()

    df_sub = df_sub.set_index("reportedDate")
    cf_df = df_sub.loc[:, "operatingCashflow":"FreeCashFlow"]
    cf_yoy = cf_df.pct_change(periods=4)
    cf_yoy.columns = [c + "_YoY" for c in cf_yoy.columns]
    display(cf_yoy)
    return cf_yoy


def run_extended_analysis(
    df_merged: pd.DataFrame,
    df_merged_2: pd.DataFrame,
    df_weekly: pd.DataFrame | None = None,
) -> None:
    """Run the second-notebook block: optional stock monthly seasonality, EPS seasonality, correlations, YoY panels, cash flows.

    Pass ``df_weekly`` (normalized weekly OHLC from the pipeline, e.g. ``df_2``) to
    include average **stock** MoM % by calendar month. The fiscal-month bar for
    **EPS** uses ``df_merged`` only.
    """
    if df_weekly is not None:
        plot_avg_stock_mom_pct_by_calendar_month(df_weekly)

    cycle = eps_cycle_by_fiscal_month(df_merged)
    sns.barplot(x="fiscal_month", y="reportedEPS_diff", data=cycle)
    plt.title(
        "Average EPS Difference QoQ by fiscal month",
        fontdict={"fontsize": 14, "fontweight": "bold"},
    )
    plt.show()

    correlation_eps_yoy(df_merged)
    plot_eps_change_by_year(df_merged, "reportedEPS_diff")
    plot_cash_flow_analysis(df_merged_2)
