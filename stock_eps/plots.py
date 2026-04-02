"""Matplotlib / seaborn figures for EPS workflows."""

from __future__ import annotations

from typing import Literal

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


def plot_eps_vs_stock(df_merged: pd.DataFrame) -> None:
    fig, ax1 = plt.subplots(figsize=(20, 10))
    ax2 = ax1.twinx()

    sns.lineplot(
        x="reportedDate",
        y="reportedEPS",
        data=df_merged,
        ax=ax1,
        color="orange",
        label="reportedEPS",
    )
    sns.lineplot(
        x="reportedDate",
        y="estimatedEPS",
        data=df_merged,
        ax=ax1,
        color="red",
        label="estimatedEPS",
    )
    sns.lineplot(
        x="reportedDate",
        y="4. close",
        data=df_merged,
        ax=ax2,
        color="green",
        label="Stock Price",
    )

    ax1.set_xlabel("")
    ax1.set_ylabel("Earnings Per Share", fontsize=25)
    ax2.set_ylabel("Stock Price", fontsize=25)
    ax1.set_title("EPS & Stock Price", fontsize=25)

    legend1 = ax1.legend(loc="upper left", fontsize="x-large")
    legend2 = ax2.legend(loc="upper right", fontsize="x-large")
    legend1.set_zorder(100)
    legend2.set_zorder(100)

    last_date = df_merged["reportedDate"].iloc[-3]
    ax1.axvline(x=last_date, linestyle="dotted", color="black")
    ax1.invert_yaxis()
    ax1.grid(True, linestyle="dotted", zorder=0)
    ax2.grid(True, linestyle="dotted", zorder=0)
    plt.show()


def plot_consensus_estimates(
    consensus: pd.DataFrame,
    quarter_or_annual: Literal["quarter", "annual"],
) -> None:
    cons = consensus.astype(float)
    if quarter_or_annual == "quarter":
        cons = cons.iloc[:, :2]
    elif quarter_or_annual == "annual":
        cons = cons.iloc[:, 2:4]
    else:
        print("wrong input")
        return

    sns.set(style="darkgrid")
    plt.figure(figsize=(14, 10))
    ax = sns.lineplot(data=cons, linewidth=3.0)
    ax.invert_xaxis()
    plt.title(f"{quarter_or_annual.upper()} EPS Consensus Trends", fontsize=25)
    plt.xlabel("Date", fontsize=25)
    plt.ylabel("EPS", fontsize=25)
    plt.legend(fontsize="x-large", loc="upper left", bbox_to_anchor=(1, 1))
    plt.show()


def plot_reported_eps_hbar(eps_df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(15, 15))
    bars = ax.barh(
        eps_df.index, eps_df["reportedEPS"], color="black", edgecolor="black", linewidth=0.8
    )
    ax.set_xlabel("Reported EPS", fontsize=25)
    ax.set_ylabel("Reported Date", fontsize=20)
    ax.set_title("Reported EPS by Period", fontsize=25)

    for bar in bars:
        value = bar.get_width()
        if value < 0:
            ax.text(
                value,
                bar.get_y() + bar.get_height() / 2,
                f"{value:.2f}",
                va="center",
                ha="right",
                color="black",
            )
        else:
            ax.text(
                value,
                bar.get_y() + bar.get_height() / 2,
                f"{value:.2f}",
                va="center",
                ha="left",
                color="black",
            )

    ax.set_facecolor("lightgray")
    ax.tick_params(axis="both", colors="black")
    ax.grid(axis="x", linestyle="--", alpha=0.7)
    plt.tight_layout()
    plt.show()


def plot_avg_stock_mom_pct_by_calendar_month(
    df_weekly: pd.DataFrame,
    *,
    close_col: str = "4. close",
    date_col: str = "reportedDate",
) -> None:
    """
    **4×3 grid** of **horizontal** bar charts—one panel per calendar month.

    Each panel lists **years** on the vertical axis (oldest at the bottom). Each bar is
    that **year’s** % price change for **that month only** (prior month-end close → this
    month-end close, from split-adjusted weekly closes). The title shows historical
    **frequency** of up vs down months; each bar is **labeled** with its return (%).
    """
    import calendar

    s = (
        df_weekly.sort_values(date_col)
        .set_index(date_col)[close_col]
        .astype(float)
    )
    monthly_last = s.resample("ME").last()
    mom_pct = monthly_last.pct_change() * 100
    mom_pct = mom_pct.dropna()

    frame = mom_pct.rename("pct").reset_index()
    period_col = frame.columns[0]
    frame["year"] = frame[period_col].dt.year
    frame["month"] = frame[period_col].dt.month

    month_labels = list(calendar.month_name)[1:]
    # sharex=False so each month can set its own x range (bar % labels need room).
    fig, axes = plt.subplots(4, 3, figsize=(18, 20), sharex=False)
    axes_grid = np.atleast_2d(np.asarray(axes))

    for m in range(1, 13):
        r, c = (m - 1) // 3, (m - 1) % 3
        ax = axes_grid[r, c]
        sub = frame[frame["month"] == m].sort_values("year", ascending=True)

        if sub.empty:
            ax.set_title(month_labels[m - 1], fontsize=12, fontweight="bold")
            ax.text(0.5, 0.5, "No data", ha="center", va="center", transform=ax.transAxes)
            ax.axvline(0, color="gray", linewidth=0.8)
            continue

        years = sub["year"].to_numpy()
        vals = sub["pct"].to_numpy(dtype=float)
        y_pos = np.arange(len(years))
        n_m = len(vals)
        n_pos = int(np.sum(vals > 0))
        n_neg = int(np.sum(vals < 0))
        n_flat = int(np.sum(vals == 0))
        pct_pos = 100.0 * n_pos / n_m
        pct_neg = 100.0 * n_neg / n_m
        title_extra = f"{pct_pos:.0f}% pos · {pct_neg:.0f}% neg"
        if n_flat > 0:
            title_extra += f" ({n_flat} flat)"
        ax.set_title(
            f"{month_labels[m - 1]}  —  {title_extra}",
            fontsize=11,
            fontweight="bold",
        )

        colors = ["#2ca02c" if v >= 0 else "#c0392b" for v in vals]
        ax.barh(y_pos, vals, color=colors, edgecolor="black", linewidth=0.35, height=0.7)
        ax.set_yticks(y_pos)
        ax.set_yticklabels([str(y) for y in years], fontsize=9)
        ax.axvline(0, color="gray", linewidth=0.9)
        ax.grid(axis="x", linestyle=":", alpha=0.55)
        ax.tick_params(axis="x", labelsize=8)

        x_min = min(0.0, float(np.nanmin(vals)))
        x_max = max(0.0, float(np.nanmax(vals)))
        span = x_max - x_min if x_max != x_min else max(abs(x_max), 1.0)
        pad = 0.04 * span + 0.25  # room for % labels past bar ends
        ax.set_xlim(x_min - pad, x_max + pad)

        for yp, v in zip(y_pos, vals):
            label = f"{v:+.1f}%"
            if v >= 0:
                ax.text(
                    v + 0.012 * span + 0.05,
                    yp,
                    label,
                    va="center",
                    ha="left",
                    fontsize=8,
                    color="#1a1a1a",
                )
            else:
                ax.text(
                    v - 0.012 * span - 0.05,
                    yp,
                    label,
                    va="center",
                    ha="right",
                    fontsize=8,
                    color="#1a1a1a",
                )

    fig.suptitle(
        "Monthly stock % return by calendar month (each horizontal bar = one year)\n"
        "Month-end close vs prior month-end; split-adjusted weekly data",
        fontsize=14,
        fontweight="bold",
        y=1.01,
    )
    fig.supxlabel("Return (%) — green gain, red loss", fontsize=11, y=0.02)
    plt.tight_layout(rect=(0, 0.02, 1, 0.98))
    plt.show()
