"""Modular EPS / cash-flow tooling split out from ``Stock_Market_EPS.ipynb``."""

from stock_eps.advanced import (
    correlation_eps_yoy,
    eps_cycle_by_fiscal_month,
    plot_cash_flow_analysis,
    plot_eps_change_by_year,
    run_extended_analysis,
)
from stock_eps.analysis import build_eps_frame, quarterly_eps_averages
from stock_eps.pipeline import load_earnings_and_cash_flow, process_data
from stock_eps.plots import (
    plot_avg_stock_mom_pct_by_calendar_month,
    plot_consensus_estimates,
    plot_eps_vs_stock,
    plot_reported_eps_hbar,
)
from stock_eps.settings import configure_notebook, get_api_key

__all__ = [
    "configure_notebook",
    "get_api_key",
    "process_data",
    "load_earnings_and_cash_flow",
    "build_eps_frame",
    "quarterly_eps_averages",
    "plot_eps_vs_stock",
    "plot_reported_eps_hbar",
    "plot_avg_stock_mom_pct_by_calendar_month",
    "plot_consensus_estimates",
    "run_extended_analysis",
    "eps_cycle_by_fiscal_month",
    "plot_eps_change_by_year",
    "correlation_eps_yoy",
    "plot_cash_flow_analysis",
]
